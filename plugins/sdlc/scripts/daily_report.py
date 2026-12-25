#!/usr/bin/env python3
"""Post each new sdlc finding of the last 24 hours as a GitHub issue on the plugin repository (T-0993).

Usage: daily_report.py run [--repo PATH] [--target OWNER/NAME] [--since ISO] [--dry-run] [--max N] [--force]
       daily_report.py selftest

`run` collects the repo's fingerprint with `fleet_collect.py collect <repo> --since <24 hours ago> --gh`, runs
`fleet_detect.py detect` on it (the calls /sdlc:fleet-retro steps 1 and 2 make), and posts one issue per new
finding with `gh api -X POST repos/<target>/issues` (REST only, never GraphQL, T-0998; `gh issue` is never called).
It posts, so it needs a local session: a Claude Code cloud thread's proxy refuses every REST write with HTTP 403
(observed 2026-12-14, T-1013). Findings of one rule in one repo share one issue. Target:
--target, else a `report_target: OWNER/NAME` line in the repo's `.sdlc/config`, else kimgranlund/nonoun-work.

  title    [daily-report] <rule> in <repo name>
  body     rule, measured value, threshold, scope, plugin version, host version, repo name, the fingerprint
           evidence path, an excerpt of the evidence (at most 20 lines), `redacted N lines`, and the hidden
           marker line <!-- daily-report rule=<rule> repo=<repo name> -->
  dedupe   an open issue on the target whose body holds the same marker gets no new issue (`dup: <rule> #N`); the
           candidates are the first 100 hits of `gh api search/issues` for repo:<target> is:issue is:open
           in:title "<title>"
  cap      at most --max new issues per run (default 3); the rest print as `held: <rule>`
  redact   every body line that matches a credential pattern (ghp_, gho_, sk-, xox, AKIA, -----BEGIN, token=,
           password=) is dropped before the body leaves the repository
  state    .sdlc/runtime/daily-report.json holds the last run time; a run under 24 hours after it prints
           `ran <time>; next after <time>` and exits 0 without collecting, unless --force. --dry-run writes none.

--dry-run prints each issue it would post and calls no `gh` command. A `gh` failure exits 1 and posts
nothing further. Exit 0 ok (with or without findings), 1 a collect, detect or gh failure, 2 usage.
Standard library only.
"""
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import roots  # noqa: E402  the project settings (T-1336)

DEFAULT_TARGET = 'kimgranlund/nonoun-work'
DEFAULT_MAX = 3
EXCERPT_LINES = 20
INTERVAL = datetime.timedelta(hours=24)
STATE = os.path.join('.sdlc', 'runtime', 'daily-report.json')
CRED_RE = re.compile(r'ghp_|gho_|(?<![A-Za-z0-9_-])sk-|xox[a-z]?-|AKIA[0-9A-Z]|-----BEGIN|token=|password=',
                     re.IGNORECASE)
USAGE = ('usage: daily_report.py run [--repo PATH] [--target OWNER/NAME] [--since ISO] [--dry-run] [--max N] '
         '[--force]\n       daily_report.py selftest')


class GhError(Exception):
    pass


def now_utc():
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)


def iso(dt):
    return dt.strftime('%Y-%m-%dT%H:%M:%SZ')


def parse_iso(text):
    try:
        t = text.strip()
        if t.endswith(('Z', 'z')):
            t = t[:-1] + '+00:00'
        dt = datetime.datetime.fromisoformat(t)
    except (AttributeError, ValueError):
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=datetime.timezone.utc)


def repo_name(repo):
    """The main checkout's folder name (a lane worktree reports as its repository, not its lane)."""
    try:
        common = subprocess.run(['git', '-C', repo, 'rev-parse', '--path-format=absolute', '--git-common-dir'],
                                capture_output=True, text=True, timeout=10)
        if common.returncode == 0 and common.stdout.strip():
            return os.path.basename(os.path.dirname(os.path.realpath(common.stdout.strip())))
    except (OSError, subprocess.SubprocessError):
        pass
    return os.path.basename(os.path.realpath(repo))


def config_target(repo):
    try:
        for line in (roots.read_config(os.path.join(repo, '.sdlc')) or '').split('\n'):
            m = re.match(r'\s*report_target:\s*(\S+)', line)
            if m:
                return m.group(1)
    except OSError:
        pass
    return None


def read_state(repo):
    try:
        with open(os.path.join(repo, STATE), encoding='utf-8') as f:
            return parse_iso(json.load(f).get('last_run', ''))
    except (OSError, ValueError, AttributeError):
        return None


def write_state(repo, when):
    path = os.path.join(repo, STATE)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump({'last_run': iso(when)}, f)
        f.write('\n')


def collect_and_detect(repo, since):
    """(fingerprint, [finding]) from the real fleet_collect.py and fleet_detect.py."""
    tmp = tempfile.mkdtemp(prefix='daily-report-')
    try:
        fp_path = os.path.join(tmp, 'fingerprint.json')
        with open(fp_path, 'w', encoding='utf-8') as out:
            r = subprocess.run([sys.executable, os.path.join(HERE, 'fleet_collect.py'), 'collect', repo,
                                '--since', since, '--gh'], stdout=out, stderr=subprocess.PIPE, text=True)
        if r.returncode != 0:
            raise RuntimeError('fleet_collect failed: %s' % r.stderr.strip())
        d = subprocess.run([sys.executable, os.path.join(HERE, 'fleet_detect.py'), 'detect', fp_path],
                           capture_output=True, text=True)
        if d.returncode != 0:
            raise RuntimeError('fleet_detect failed: %s' % d.stderr.strip())
        with open(fp_path, encoding='utf-8') as f:
            fp = json.load(f)
        return fp, [json.loads(line) for line in d.stdout.splitlines() if line.strip()]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def marker(rule, name):
    return '<!-- daily-report rule=%s repo=%s -->' % (rule, name)


def excerpt(fp, evidence):
    """At most EXCERPT_LINES lines of the object holding each evidence path, as indented JSON."""
    import fleet_detect
    lines = []
    for part in [p.strip() for p in evidence.split(' + ')]:
        parent = re.sub(r'(\.[A-Za-z_]\w*|\[[^\]]*\])$', '', part)
        val = fleet_detect.evidence_value(fp, parent) if parent and parent != part else fleet_detect.evidence_value(fp, part)
        lines.append('%s:' % (parent if parent and parent != part else part))
        lines.extend(json.dumps(val, indent=2, sort_keys=True, default=str).splitlines())
    return lines[:EXCERPT_LINES]


def redact(lines):
    kept = [ln for ln in lines if not CRED_RE.search(ln)]
    return kept, len(lines) - len(kept)


def build_issue(fp, group, name):
    """(title, body) for the findings of one rule in one repo."""
    first = group[0]
    env = fp.get('env') if isinstance(fp.get('env'), dict) else {}
    plugin = env.get('plugin') if isinstance(env.get('plugin'), dict) else {}
    lines = [
        'Daily sdlc report finding.',
        '',
        '- rule: `%s`' % first['rule'],
        '- value: `%s`' % json.dumps(first.get('value')),
        '- threshold: `%s`' % json.dumps(first.get('threshold')),
        '- scope: %s' % first.get('scope', 'repo'),
        '- plugin version: %s' % plugin.get('version', 'unknown'),
        '- host version: %s' % env.get('claude_version', 'unknown'),
        '- repo: %s' % name,
        '- evidence: `%s`' % first.get('evidence', ''),
    ]
    if first.get('detail'):
        lines.append('- detail: %s' % json.dumps(first['detail'], sort_keys=True, default=str))
    for more in group[1:]:
        lines.append('- also: `%s` = `%s`' % (more.get('evidence', ''), json.dumps(more.get('value'))))
    lines += ['', 'Evidence excerpt:', '', '```']
    lines += excerpt(fp, first.get('evidence', ''))
    lines += ['```']
    kept, dropped = redact(lines)
    kept += ['', 'redacted %d lines' % dropped, marker(first['rule'], name)]
    return '[daily-report] %s in %s' % (first['rule'], name), '\n'.join(kept) + '\n'


def gh(args, env=None):
    """Run `gh api <args>` (REST; never `gh issue` or GraphQL) and return its stdout."""
    args = ['api'] + args
    try:
        r = subprocess.run(['gh'] + args, capture_output=True, text=True, env=env, timeout=120)
    except (OSError, subprocess.SubprocessError) as e:
        raise GhError('gh %s: %s' % (' '.join(args[:4]), e))
    if r.returncode != 0:
        raise GhError('gh %s exited %d: %s' % (' '.join(args[:4]), r.returncode, r.stderr.strip()))
    return r.stdout


def open_issue(target, title, mark, env=None):
    """The number of an open issue on target whose body holds mark, else None."""
    q = 'repo:%s is:issue is:open in:title "%s"' % (target, title.replace('"', ''))
    out = gh(['-X', 'GET', 'search/issues', '-f', 'q=' + q, '-f', 'per_page=100'], env)
    try:
        items = (json.loads(out or '{}') or {}).get('items') or []
    except (ValueError, AttributeError):
        raise GhError('gh api search/issues: not a JSON object')
    for it in items:
        if isinstance(it, dict) and mark in (it.get('body') or ''):
            return it.get('number')
    return None


def run(repo='.', target=None, since=None, dry_run=False, max_new=DEFAULT_MAX, force=False, source=None,
        env=None, now=None, out=sys.stdout):
    now = now or now_utc()
    last = read_state(repo)
    if last is not None and now - last < INTERVAL and not force:
        print('ran %s; next after %s' % (iso(last), iso(last + INTERVAL)), file=out)
        return 0
    target = target or config_target(repo) or DEFAULT_TARGET
    since = since or iso(now - INTERVAL)
    try:
        fp, findings = (source or collect_and_detect)(repo, since)
    except (RuntimeError, OSError, ValueError) as e:
        print('daily_report: %s' % e, file=sys.stderr)
        return 1
    name = repo_name(repo)
    groups = {}
    for f in findings:
        if isinstance(f, dict) and f.get('rule'):
            groups.setdefault(f['rule'], []).append(f)
    if not groups:
        print('no findings', file=out)
    posted = 0
    try:
        for rule, group in groups.items():
            title, body = build_issue(fp, group, name)
            if posted >= max_new:
                print('held: %s' % rule, file=out)
                continue
            if dry_run:
                print('would post to %s: %s\n%s' % (target, title, body), file=out)
                posted += 1
                continue
            number = open_issue(target, title, marker(rule, name), env)
            if number is not None:
                print('dup: %s #%s' % (rule, number), file=out)
                continue
            resp = gh(['-X', 'POST', 'repos/%s/issues' % target, '-f', 'title=' + title, '-f', 'body=' + body], env)
            try:
                url = (json.loads(resp) or {}).get('html_url') or ''
            except (ValueError, AttributeError):
                url = ''
            print('posted: %s %s' % (rule, url), file=out)
            posted += 1
    except GhError as e:
        print('daily_report: %s; posted nothing further' % e, file=sys.stderr)
        return 1
    if not dry_run:
        write_state(repo, now)
    return 0


def main(argv):
    if not argv or argv[0] in ('-h', '--help'):
        print(USAGE, file=sys.stderr)
        return 2
    if argv[0] == 'selftest':
        return selftest(mutants='--no-mutants' not in argv)
    if argv[0] != 'run':
        print(USAGE, file=sys.stderr)
        return 2
    opts = {'repo': '.', 'target': None, 'since': None, 'dry_run': False, 'max_new': DEFAULT_MAX, 'force': False}
    rest, i = argv[1:], 0
    while i < len(rest):
        a = rest[i]
        if a == '--dry-run':
            opts['dry_run'] = True
        elif a == '--force':
            opts['force'] = True
        elif a in ('--repo', '--target', '--since', '--max') and i + 1 < len(rest):
            i += 1
            key = {'--repo': 'repo', '--target': 'target', '--since': 'since', '--max': 'max_new'}[a]
            opts[key] = rest[i]
        else:
            print(USAGE, file=sys.stderr)
            return 2
        i += 1
    try:
        opts['max_new'] = int(opts['max_new'])
    except ValueError:
        print(USAGE, file=sys.stderr)
        return 2
    if opts['since'] and parse_iso(opts['since']) is None:
        print('daily_report: not a date: %s' % opts['since'], file=sys.stderr)
        return 2
    if not os.path.isdir(opts['repo']):
        print('daily_report: no such repo directory: %s' % opts['repo'], file=sys.stderr)
        return 2
    return run(**opts)


# --- selftest ----------------------------------------------------------------

FAKE_GH = r'''#!/usr/bin/env python3
import json, os, sys
log = os.environ['FAKE_GH_LOG']
with open(log, 'a') as f:
    f.write(json.dumps(sys.argv[1:]) + '\n')
a = sys.argv[1:]
# refuses GraphQL as a cloud thread's proxy does (T-0998): `gh issue`, `gh pr` and `gh api graphql` get 403. The real
# proxy also refuses the REST post (T-1013); this fake lets it through to test dedupe and redaction.
if a[:1] != ['api'] or 'graphql' in a:
    sys.stderr.write('HTTP 403: GraphQL is not available; use the REST API\n')
    sys.exit(1)
kind = 'create' if '-X' in a and a[a.index('-X') + 1] == 'POST' else 'list'
if os.environ.get('FAKE_GH_FAIL') == kind:
    sys.stderr.write('fake gh failure\n')
    sys.exit(1)
if kind == 'list' and 'search/issues' in a:
    with open(os.environ['FAKE_GH_OPEN']) as f:
        print(json.dumps({'total_count': 0, 'items': json.loads(f.read() or '[]')}))
elif kind == 'create' and len(a) > 3 and a[3].startswith('repos/') and a[3].endswith('/issues'):
    print(json.dumps({'number': 1, 'html_url': 'https://github.com/fake/repo/issues/1'}))
else:
    sys.stderr.write('fake gh: unexpected ' + ' '.join(a) + '\n')
    sys.exit(3)
'''

MUTANTS = [
    ('dedupe disabled', '            if number is not None:\n', '            if False:\n'),
    ('old gh issue create call', "            resp = gh(['-X', 'POST', 'repos/%s/issues' % target, '-f', 'title=' + title, '-f', 'body=' + body], env)\n",
     "            resp = subprocess.run(['gh', 'issue', 'create', '--repo', target, '--title', title, '--body', body],\n"
     "                                 capture_output=True, text=True, env=env).stdout\n"),
    ('redaction disabled', "    kept = [ln for ln in lines if not CRED_RE.search(ln)]\n",
     "    kept = list(lines)\n"),
]


def selftest(mutants=True):
    misses = []

    def ok(name, cond):
        print(('ok: ' if cond else 'FAIL: ') + name)
        if not cond:
            misses.append(name)

    tmp = tempfile.mkdtemp(prefix='daily-report-selftest-')
    try:
        fakebin = os.path.join(tmp, 'bin')
        os.makedirs(fakebin)
        with open(os.path.join(fakebin, 'gh'), 'w') as f:
            f.write(FAKE_GH)
        os.chmod(os.path.join(fakebin, 'gh'), 0o755)
        log, open_file = os.path.join(tmp, 'gh.log'), os.path.join(tmp, 'open.json')
        env = dict(os.environ, PATH=fakebin + os.pathsep + os.environ.get('PATH', ''), FAKE_GH_LOG=log,
                   FAKE_GH_OPEN=open_file)
        env.pop('FAKE_GH_FAIL', None)

        fp = {'repo': '/x/demo', 'env': {'plugin': {'version': '1.6.1'}, 'claude_version': '9.9.9 (Claude Code)'},
              'runs': {'by_ticket': {'t1': {'planner': 7, 'note': 'GH_TOKEN token=abc123'},
                                     't2': {'planner': 6}},
                       'interrupted': {'count': 3, 'lost_min_total': 200}, 'limit_markers': {'count': 2}},
              'processes': {'chromium': {'count': 40, 'rss_mb': 100}}}
        findings = [
            {'rule': 'planner_results_per_ticket', 'repo': '/x/demo', 'scope': 'repo',
             'evidence': 'runs.by_ticket["t1"].planner', 'value': 7, 'threshold': 5},
            {'rule': 'planner_results_per_ticket', 'repo': '/x/demo', 'scope': 'repo',
             'evidence': 'runs.by_ticket["t2"].planner', 'value': 6, 'threshold': 5},
            {'rule': 'stall_attempts', 'repo': '/x/demo', 'scope': 'repo',
             'evidence': 'runs.interrupted.count + runs.limit_markers.count', 'value': 5, 'threshold': 3},
            {'rule': 'chromium_load', 'repo': '/x/demo', 'scope': 'machine',
             'evidence': 'processes.chromium.count', 'value': 40, 'threshold': 30},
            {'rule': 'plan_review_share', 'repo': '/x/demo', 'scope': 'repo',
             'evidence': 'plan_review_share', 'value': 0.6, 'threshold': 0.4},
        ]
        canned = lambda repo, since: (json.loads(json.dumps(fp)), [dict(f) for f in findings])
        repo = os.path.join(tmp, 'demo')
        os.makedirs(os.path.join(repo, '.sdlc'))
        name = repo_name(repo)
        t0 = datetime.datetime(2026, 12, 11, 8, 0, tzinfo=datetime.timezone.utc)

        def reset(open_issues=()):
            for p in (log, os.path.join(repo, STATE)):
                if os.path.exists(p):
                    os.remove(p)
            with open(open_file, 'w') as f:
                json.dump(list(open_issues), f)

        def calls(kind):
            if not os.path.exists(log):
                return []
            with open(log) as f:
                rows = [json.loads(line) for line in f if line.strip()]
            # each REST call read back as (kind, {'--repo': target, '--title': ..., '--body': ...})
            seen = []
            for r in rows:
                post = '-X' in r and r[r.index('-X') + 1] == 'POST'
                if r[:1] != ['api'] or ('create' if post else 'list') != kind:
                    continue
                f = dict(x.split('=', 1) for x in (r[i + 1] for i, y in enumerate(r) if y == '-f'))
                tgt = r[3][len('repos/'):-len('/issues')] if post else f.get('q', '').split()[0][len('repo:'):]
                seen.append(['issue', kind, '--repo', tgt, '--title', f.get('title'), '--body', f.get('body')])
            return seen

        def go(**kw):
            buf = _Buf()
            args = dict(repo=repo, source=canned, env=env, now=t0, out=buf)
            args.update(kw)
            return run(**args), buf.text

        # a new finding posts once, the cap holds
        reset()
        rc, text = go(max_new=3)
        created = calls('create')
        ok('new findings post, exit 0', rc == 0 and len(created) == 3)
        ok('cap holds: 4 rule groups, 3 posted, one held line', text.count('held: ') == 1 and 'held: plan_review_share' in text)
        ok('title shape', created and created[0][created[0].index('--title') + 1]
           == '[daily-report] planner_results_per_ticket in %s' % name)
        body = created[0][created[0].index('--body') + 1] if created else ''
        ok('body carries the marker', marker('planner_results_per_ticket', name) in body)
        ok('body carries rule, value, threshold, versions and evidence',
           all(s in body for s in ('`planner_results_per_ticket`', 'value: `7`', 'threshold: `5`', '1.6.1',
                                   '9.9.9', 'runs.by_ticket["t1"].planner', 'scope: repo')))
        ok('target defaults to the plugin repository', created and created[0][created[0].index('--repo') + 1] == DEFAULT_TARGET)
        ok('state file written', read_state(repo) == t0)

        # a credential line is redacted
        ok('credential line dropped', 'token=abc123' not in body and 'redacted 1 lines' in body)
        ok('redact unit: each pattern drops its line',
           redact(['a ghp_x', 'gho_y', 'sk-abc', 'xoxb-1', 'AKIAABCD', '-----BEGIN KEY', 'password=1', 'fine',
                   'run --task-dir x'])[1] == 7)
        ok('excerpt is capped at 20 lines', len(excerpt({'a': {'b': list(range(50))}}, 'a.b')) <= EXCERPT_LINES)

        # a run under 24 hours is skipped
        rc, text = go(now=t0 + datetime.timedelta(hours=3))
        ok('run under 24h skipped', rc == 0 and text.startswith('ran 2026-12-11T08:00:00Z; next after 2026-12-12T08:00:00Z')
           and len(calls('create')) == 3)
        rc, text = go(now=t0 + datetime.timedelta(hours=25), max_new=0)
        ok('run after 24h collects again', rc == 0 and 'held: ' in text)

        # a repeat finding is deduped
        reset([{'number': 42, 'body': 'x\n' + marker('planner_results_per_ticket', name) + '\n'},
               {'number': 43, 'body': 'other ' + marker('stall_attempts', 'another-repo')}])
        rc, text = go(max_new=1)
        created = calls('create')
        ok('repeat finding deduped', rc == 0 and 'dup: planner_results_per_ticket #42' in text
           and not any('planner_results_per_ticket' in ' '.join(c) for c in created))
        ok('a marker of another repo does not dedupe', len(created) == 1 and 'stall_attempts' in ' '.join(created[0]))

        # --dry-run posts nothing
        reset()
        rc, text = go(dry_run=True)
        ok('dry run posts nothing and calls no gh command', rc == 0 and not os.path.exists(log))
        ok('dry run prints each issue', text.count('would post to %s: [daily-report]' % DEFAULT_TARGET) == 3)
        ok('dry run writes no state', read_state(repo) is None)

        # no findings
        rc, text = go(source=lambda r, s: (fp, []))
        ok('no findings line', rc == 0 and 'no findings' in text and calls('create') == [])

        # target from .sdlc/config, then --target
        reset()
        with open(os.path.join(repo, '.sdlc', 'config'), 'w') as f:
            f.write('report_target: someone/elsewhere\n')
        go(max_new=1)
        c = calls('create')
        ok('report_target in .sdlc/config wins over the default', c and c[0][c[0].index('--repo') + 1] == 'someone/elsewhere')
        reset()
        go(max_new=1, target='flag/target')
        c = calls('create')
        ok('--target wins over the config', c and c[0][c[0].index('--repo') + 1] == 'flag/target')
        os.remove(os.path.join(repo, '.sdlc', 'config'))

        # a gh failure posts nothing further
        reset()
        rc, text = go(env=dict(env, FAKE_GH_FAIL='create'))
        ok('gh create failure exits 1 after one attempt', rc == 1 and len(calls('create')) == 1)
        ok('gh failure writes no state', read_state(repo) is None)
        reset()
        rc, text = go(env=dict(env, FAKE_GH_FAIL='list'))
        ok('gh list failure exits 1 and posts nothing', rc == 1 and calls('create') == [])
        rc, _ = go(source=lambda r, s: (_ for _ in ()).throw(RuntimeError('collect broke')))
        ok('a collect failure exits 1', rc == 1)

        # the CLI parses its flags
        rc = subprocess.run([sys.executable, os.path.abspath(__file__), 'run', '--max', 'x'],
                            capture_output=True).returncode
        ok('bad --max is a usage error', rc == 2)

        # negative controls: a mutant with dedupe or redaction disabled must fail this selftest
        if mutants:
            src = open(os.path.abspath(__file__), encoding='utf-8').read()
            for label, old, new in MUTANTS:
                ok('mutant site present: %s' % label, src.count(old) == 1)
                path = os.path.join(tmp, 'mutant.py')
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(src.replace(old, new, 1))
                r = subprocess.run([sys.executable, path, 'selftest', '--no-mutants'], capture_output=True, text=True,
                                   env=dict(os.environ, PYTHONPATH=HERE))
                ok('mutant fails the selftest: %s' % label, r.returncode != 0 and 'FAIL: ' in r.stdout)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print('daily_report selftest: %s' % ('ok' if not misses else '%d failed' % len(misses)))
    return 1 if misses else 0


class _Buf(object):
    def __init__(self):
        self.text = ''

    def write(self, s):
        self.text += s

    def flush(self):
        pass


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
