#!/usr/bin/env python3
"""Tickets as GitHub issues (T-0997, Python 3.9+, stdlib only): the gh calls and the text mapping behind the
`ticket_store: github` line of <root>/config, which tickets.py reads. The file store calls gh only for the label
status:claimed on plain issues, and only with an `issue_labels: on` line (T-1322).

  ticket_issues.py selftest [--list] [--shard i/n] [--no-mutants] [--case NAME[,NAME...]]

Every GitHub call is one REST `gh api -X <method> <path>` (gh_api), never one of the GraphQL-backed gh subcommands,
which a Claude Code cloud thread's proxy refuses (T-0998). That proxy also refuses every REST write (POST, PATCH,
DELETE) with HTTP 403 and answers only reads (observed 2026-12-14, T-1013): a write raises GhError with proxy set, and
tickets.py prints CLOUD_REFUSAL, so issue-store tickets are read-only in a cloud thread, except that `new` writes a
ticket draft for a local session to file (T-1048). It runs with cwd = the checkout's git toplevel, so the
path `repos/{owner}/{repo}` resolves from the checkout when <root>/config has no `ticket_repo: OWNER/NAME` line.

Mapping (one issue per ticket):
  title   `T-NNNN: <title>`
  body    the local handoff text with its `issue: <n>` line removed and a `slug: <slug>` line after `id:`; the local
          handoff written from an issue is the reverse (local_text)
  labels  `ticket`, the id `T-NNNN`, `status:<s>`, `size:L<n>`, `priority:P<n>`, `type:<t>`; on every read the
          labels win over the body front matter for those four fields (label_fields); other labels are kept
  claim   the create-only remote ref refs/sdlc/claims/<id> (POST git/refs, HTTP 422 `Reference already exists` when held); ids reserve
          refs/sdlc/ids/<id> the same way
  plain   an issue a ticket names in `source_issues:`, or one `tickets.py mark` names, only gets or loses the label
          status:claimed, through the endpoints of that one label (T-1322)
Issue text read back is data: nothing here acts on it, and a role reads it only from the local handoff `claim` wrote.

selftest writes a fake gh (FAKE_GH) to a temp bin on PATH, with its state in JSON files under FAKE_GH_DIR, and drives
the tickets.py CLI in four throwaway roots that share one fake remote, as four sessions would; it prints
`case <name> ok` per case. Then it runs the cases on a copy of the scripts dir per mutant and prints
`mutant <name> red` when the copy fails them. It exits 1 when a case fails or a mutant stays green. --case runs only the
named cases (those with their own fake remote); each copy runs `new` and its target, including earlier
steps on the same remote. For gh-issue, `new` itself must catch the forbidden command.
--list prints each case and numbered mutant without running them. --shard i/n selects one part of that list.
The store and migration cases each share a remote within their group, so keep their source order together."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import roots  # same scripts/ dir: Fail, so a gh failure reaches tickets.run as a refusal

ISSUE_KEY = "issue"  # the local handoff's front matter key for the issue number
SLUG_KEY = 'slug'
GH_TIMEOUT = 60
PAGE = 100
TICKET_LABEL = 'ticket'
CLAIMED_LABEL = 'status:claimed'  # T-1322: also on a plain issue somebody works on now
CLAIMED_PATH = '/labels/status%3Aclaimed'
CLAIMED_LOOK = {'color': 'fbca04', 'description': 'Being worked on now'}
FIELDS = ('status', 'size', 'priority', 'type')  # the front matter fields the labels carry
DROP_KEYS = (ISSUE_KEY, SLUG_KEY, 'branch', 'worktree')  # never compared between a local handoff and its issue
TITLE_RE = re.compile(r'(T-\d{4}):[ \t]*(.*)', re.S)
ID_RE = re.compile(r'T-\d{4}')
FM_RE = re.compile(r'---\n(.*?)^---[ \t]*$', re.S | re.M)
OUTCOME_RE = re.compile(r'^## Outcome[ \t]*\n(.*?)(?=^## |\Z)', re.S | re.M)


PROXY_TEXT = 'not permitted through this proxy'  # in the cloud proxy's 403 for a REST write (T-1013)
EXISTS_TEXT = 'Reference already exists'  # GitHub's 422 for a POST of a ref that exists: the one confirmed holder
ABSENT_TEXT = 'Reference does not exist'  # GitHub's 422 for a DELETE of a missing ref: the one confirmed absence
CLOUD_REFUSAL = ('the Claude Code cloud proxy refuses GitHub writes (HTTP 403), so issue-store tickets are read-only '
                 'in a cloud thread; run this command from a local session')


class GhError(roots.Fail):
    """A gh failure: the message is gh's stderr cut to 300 characters; status is the HTTP code when gh named one;
    proxy is True for the cloud proxy's 403 refusal of a write (its text, not a bare 403: GitHub's own permission
    and rate-limit 403s are not the proxy). unknown is True when the request may have been applied though gh failed
    (T-1185): a write that met a 5xx, a timeout, or no HTTP code or JSON from a gh that ran. A 4xx is a refusal and a
    GET changes nothing, so neither is unknown."""

    def __init__(self, msg, status=None, proxy=False, unknown=False):
        super().__init__(msg)
        self.status = status
        self.proxy = proxy
        self.unknown = unknown


def gh_api(method, path, body=None, cwd=None):
    """Run one REST call and return its JSON (None for an empty answer). body goes to gh as JSON on stdin."""
    args = ['gh', 'api', '-X', method, path]
    data, write = None, method != 'GET'
    if body is not None:
        args += ['--input', '-']
        data = json.dumps(body)
    try:
        r = subprocess.run(args, input=data, capture_output=True, text=True, timeout=GH_TIMEOUT, cwd=cwd)
    except subprocess.TimeoutExpired as e:
        raise GhError(f'gh api {path}: {e}', unknown=write)
    except OSError as e:
        raise GhError(f'gh api {path}: {e}')
    if r.returncode != 0:
        code = re.search(r'HTTP (\d{3})', r.stderr or '') or re.search(r'"status":\s*"?(\d{3})', r.stdout or '')
        status = int(code.group(1)) if code else None
        raise GhError((r.stderr.strip() or r.stdout.strip() or f'gh exited {r.returncode}')[:300], status,
                      status == 403 and PROXY_TEXT in (r.stderr or ''), write and (status is None or status >= 500))
    try:
        return json.loads(r.stdout) if r.stdout.strip() else None
    except ValueError:
        raise GhError(f'gh api {path} printed no JSON', unknown=write)


def repo_path(repo=None):
    """The REST prefix: repos/<OWNER/NAME>, else gh's repos/{owner}/{repo} placeholder for the checkout."""
    return f'repos/{repo}' if repo else 'repos/{owner}/{repo}'


class Store:
    """The ticket issues of one repository. GET lists are cached until the next write through this store."""

    def __init__(self, base, cwd):
        self.base, self.cwd, self._lists = base, cwd, {}

    def api(self, method, path, body=None):
        if method != 'GET':
            self._lists.clear()
        return gh_api(method, f'{self.base}{path}', body, self.cwd)

    def issues(self, state='open'):
        """Every ticket issue (label `ticket`) in state open, closed or all; pull requests dropped."""
        return self.labelled(TICKET_LABEL, state)

    def labelled(self, label, state='open'):
        """Every issue with label in state open, closed or all; pull requests dropped."""
        if (label, state) not in self._lists:
            out, page = [], 1
            while True:
                data = self.api('GET', f'/issues?labels={label}&state={state}&per_page={PAGE}&page={page}')
                if not isinstance(data, list):
                    raise GhError(f'gh api {self.base}/issues printed no list')
                out += [i for i in data if isinstance(i, dict) and not i.get('pull_request')]
                if len(data) < PAGE:
                    break
                page += 1
            self._lists[label, state] = out
        return self._lists[label, state]

    def max_id(self):
        """The highest T-NNNN in any ticket issue title, open or closed, else 0."""
        nums = [int(m.group(1)[2:]) for i in self.issues('all') for m in [TITLE_RE.match(i.get('title') or '')] if m]
        return max(nums, default=0)

    def find(self, tid):
        """The issue whose id label and title are tid, or None."""
        data = self.api('GET', f'/issues?labels={tid}&state=all&per_page={PAGE}')
        for i in data if isinstance(data, list) else []:
            m = TITLE_RE.match(i.get('title') or '') if isinstance(i, dict) else None
            if m and m.group(1) == tid and not i.get('pull_request'):
                return i
        return None

    def get(self, number):
        return self.api('GET', f'/issues/{number}')

    def look_claimed(self, labels):
        """T-1322: before a write that puts the label status:claimed on an issue: make the label with its colour and
        description when the repository has none (GitHub would make it without). GitHub answers 422 and changes nothing
        when the label exists; that and any other failure is ignored, so the look never stops a claim."""
        if CLAIMED_LABEL not in labels:
            return
        try:
            self.api('POST', '/labels', dict(CLAIMED_LOOK, name=CLAIMED_LABEL))
        except GhError:
            pass

    def mark(self, number, on):
        """T-1322: put the label status:claimed on issue number, or take it off; nothing else of the issue changes."""
        if on:
            self.look_claimed([CLAIMED_LABEL])
            self.api('POST', f'/issues/{number}/labels', {'labels': [CLAIMED_LABEL]})
        else:
            self.api('DELETE', f'/issues/{number}{CLAIMED_PATH}')

    def marked_at(self, number):
        """The time status:claimed was last put on issue number, from its events (oldest first), or 'unknown'."""
        at, page = 'unknown', 1
        while True:
            data = self.api('GET', f'/issues/{number}/events?per_page={PAGE}&page={page}')
            for e in data:
                if e.get('event') == 'labeled' and e['label']['name'] == CLAIMED_LABEL:
                    at = e['created_at']
            if len(data) < PAGE:
                return at
            page += 1

    def create(self, title, body, labels):
        self.look_claimed(labels)
        return self.api('POST', '/issues', {'title': title, 'body': body, 'labels': labels})

    def patch(self, number, fields):
        self.look_claimed(fields.get('labels') or [])
        return self.api('PATCH', f'/issues/{number}', fields)

    def head_sha(self):
        info = self.api('GET', '')
        branch = (info or {}).get('default_branch') or 'main'
        got = self.api('GET', f'/git/ref/heads/{branch}')
        sha = ((got or {}).get('object') or {}).get('sha')
        if not sha:
            raise GhError(f'gh api {self.base}/git/ref/heads/{branch} gave no sha')
        return sha

    def create_ref(self, ref):
        """True when ref was created; False when it already exists (HTTP 422 `Reference already exists`): create only
        if absent. Any other failure, another 422 included (T-1230), raises GhError, its unknown flag set when the ref
        may exist anyway (T-1185)."""
        try:
            self.api('POST', '/git/refs', {'ref': ref, 'sha': self.head_sha()})
        except GhError as e:
            if e.status == 422 and EXISTS_TEXT in str(e):
                return False  # held: another session holds ref
            raise
        return True

    def delete_ref(self, ref):
        """Delete ref: True when deleted, False on a confirmed absence (HTTP 422 `Reference does not exist`). Any other
        refusal, another 422 or a 404 included, raises (T-1185)."""
        try:
            self.api('DELETE', f'/git/{ref}')
        except GhError as e:
            if not (e.status == 422 and ABSENT_TEXT in str(e)):
                raise
            return False
        return True


# ---------- text mapping ----------

def _head(text):
    return FM_RE.match(text.replace('\r\n', '\n'))


def drop_keys(text, keys):
    """text with every front matter line of keys removed."""
    text = text.replace('\r\n', '\n')
    m = FM_RE.match(text)
    if not m:
        return text
    pat = re.compile('(?:%s)[ \t]*:' % '|'.join(map(re.escape, keys)))
    head = ''.join(ln for ln in m.group(1).splitlines(True) if not pat.match(ln))
    return text[:m.start(1)] + head + text[m.end(1):]


def add_after(text, key, line):
    """text with line added to the front matter right after the key: line (first in the block without one)."""
    m = FM_RE.match(text)
    if not m:
        return text
    head, n = re.subn(rf'^({re.escape(key)}[ \t]*:.*)$', lambda x: x.group(1) + '\n' + line, m.group(1), count=1,
                      flags=re.M)
    if not n:
        head = line + '\n' + head
    return text[:m.start(1)] + head + text[m.end(1):]


def set_value(text, key, value):
    """text with the front matter key's value set, a trailing comment kept; unchanged without that key."""
    m = FM_RE.match(text)
    if not m:
        return text
    head = re.sub(rf'^({re.escape(key)}[ \t]*:[ \t]*)[^\s#]*', lambda x: x.group(1) + value, m.group(1), count=1,
                  flags=re.M)
    return text[:m.start(1)] + head + text[m.end(1):]


def front_value(text, key):
    """The raw value of a front matter key, comment dropped, or ''."""
    m = _head(text)
    got = re.search(rf'^{re.escape(key)}[ \t]*:[ \t]*([^#\n]*)', m.group(1), re.M) if m else None
    return got.group(1).strip() if got else ''


def body_from_local(text, slug):
    """The issue body for a local handoff: no issue line, a slug line after id."""
    return add_after(drop_keys(text, (ISSUE_KEY, SLUG_KEY)), 'id', f'{SLUG_KEY}: {slug}')


def local_text(body, number, fields=None):
    """The local handoff text for an issue body: no slug line, the issue line after id, the label fields applied."""
    text = add_after(drop_keys(body or '', (ISSUE_KEY, SLUG_KEY)), 'id', f'{ISSUE_KEY}: {number}')
    for k, v in (fields or {}).items():
        text = set_value(text, k, v)
    if not text.endswith('\n'):
        text += '\n'
    return text


def with_issue(text, number):
    """A local handoff text with its issue line set to number."""
    return add_after(drop_keys(text, (ISSUE_KEY,)), 'id', f'{ISSUE_KEY}: {number}')


def slug_of(body):
    return front_value(body or '', SLUG_KEY)


def normalize(text, fields=None):
    """The text claim, push and close compare: no issue, slug, branch or worktree line, the label fields applied,
    trailing whitespace stripped per line and at the end."""
    text = drop_keys(text or '', DROP_KEYS)
    for k, v in (fields or {}).items():
        text = set_value(text, k, v)
    return '\n'.join(ln.rstrip() for ln in text.split('\n')).rstrip()


def outcome_of(text):
    """The normalized ## Outcome section of text, or None when it has none."""
    m = OUTCOME_RE.search((text or '').replace('\r\n', '\n'))
    return normalize(m.group(1)) if m else None


def drop_outcome(text):
    """text without its ## Outcome sections (a partial close's earlier write), so a retry compares the brief alone."""
    return OUTCOME_RE.sub('', (text or '').replace('\r\n', '\n'))


def readback_problem(body, sent):
    """Why the issue body read back after close's write is not the body sent (T-1178), else None: the Outcome
    lost or changed, more than one Outcome, or a brief other than the one sent."""
    if outcome_of(body) != outcome_of(sent):
        return 'lost the ## Outcome on write'
    count = len(OUTCOME_RE.findall((body or '').replace('\r\n', '\n')))
    if count != 1:
        return f'holds {count} ## Outcome sections after the write, want 1'
    if normalize(body) != normalize(sent):
        return 'does not hold the brief close wrote'
    return None


def title_for(tid, title):
    return f"{tid}: {' '.join(str(title or '').split())}"


def label_names(issue):
    return [x.get('name') if isinstance(x, dict) else str(x) for x in (issue or {}).get('labels') or []]


def label_fields(issue):
    """{field: value} for the status:, size:, priority: and type: labels of issue."""
    out = {}
    for name in label_names(issue):
        k, sep, v = (name or '').partition(':')
        if sep and k in FIELDS and v and k not in out:
            out[k] = v
    return out


def labels_for(meta, tid):
    """The ticket's label set from its front matter meta."""
    return [TICKET_LABEL, tid] + [f'{k}:{meta[k]}' for k in FIELDS if isinstance(meta.get(k), str) and meta[k]]


def merge_labels(issue, wanted):
    """wanted plus the issue's labels this mapping does not own."""
    def owned(n):
        return n == TICKET_LABEL or ID_RE.fullmatch(n or '') or (n or '').partition(':')[0] in FIELDS
    return wanted + [n for n in label_names(issue) if n and not owned(n) and n not in wanted]


def issue_id(issue):
    m = TITLE_RE.match((issue or {}).get('title') or '')
    return m.group(1) if m else None


# ---------- selftest ----------

# A gh that refuses GraphQL as a cloud thread's proxy does (T-0998): REST `gh api` calls answer, everything else
# gets a 403. State lives in FAKE_GH_DIR: issues.json, refs.json and calls.log (one JSON argv per call); a `fail` file
# fails every call, a `drop-body` file makes PATCH ignore `body`, and a `cloud` file is the real cloud proxy
# (observed 2026-12-14, T-1013): REST reads answer, every REST write gets its 403 and verbatim message. T-1322: labels.json
# holds the repository's labels (one first used on an issue is made with GitHub's default colour ededed), events.json the
# `labeled` events per issue, and a `fail-labels` file refuses every write on a label endpoint. Error lines follow real gh: `gh: <message> (HTTP <code>)` on stderr.
FAKE_GH = r'''#!/usr/bin/env python3
import json, os, re, sys
d = os.environ['FAKE_GH_DIR']
a = sys.argv[1:]
with open(os.path.join(d, 'calls.log'), 'a') as f:
    f.write(json.dumps(a) + '\n')


def die(msg, code=1):
    sys.stderr.write(msg + '\n')
    sys.exit(code)


def load(name, default):
    try:
        with open(os.path.join(d, name)) as f:
            return json.load(f)
    except FileNotFoundError:
        return default


def save(name, value):
    with open(os.path.join(d, name), 'w') as f:
        json.dump(value, f, indent=1)


def out(value):
    print(json.dumps(value))


def set_labels(it, names):  # T-1322
    known, events = load('labels.json', {}), load('events.json', {})
    rows, had = events.setdefault(str(it['number']), []), [x['name'] for x in it['labels']]
    for x in names:
        known.setdefault(x, {'name': x, 'color': 'ededed', 'description': None})
        if x not in had:
            rows.append({'event': 'labeled', 'label': {'name': x}, 'created_at': '2026-12-01T00:00:%02dZ' % len(rows)})
    it['labels'] = [{'name': x} for x in names]
    save('labels.json', known)
    save('events.json', events)


if a[:1] != ['api'] or 'graphql' in a or '-X' not in a:
    die('HTTP 403: GraphQL is not allowed through the proxy (' + ' '.join(a[:2]) + ')')
if os.path.exists(os.path.join(d, 'fail')):
    die('gh: Bad Gateway (HTTP 502)')
i = a.index('-X')
method, path = a[i + 1], a[i + 2]
if method != 'GET' and os.path.exists(os.path.join(d, 'cloud')):  # cloud proxy: writes refused
    die('gh: Write access to this GitHub API path is not permitted through this proxy. To change files or add a '
        'branch, commit and `git push` instead, where your instructions allow it. If the push is refused, go by '
        'that refusal. (HTTP 403)')
body = json.loads(sys.stdin.read() or 'null') if '--input' in a else None
route, _, query = path.partition('?')
q = dict(kv.split('=', 1) for kv in query.split('&') if '=' in kv)
route = route.replace('repos/{owner}/{repo}', 'repos/o/r')
if not (route == 'repos/o/r' or route.startswith('repos/o/r/')):
    die('gh: Not Found (HTTP 404)')
rest = route[len('repos/o/r'):]
issues, refs = load('issues.json', []), load('refs.json', {})
m = re.fullmatch(r'/issues/(\d+)', rest)
arm = load('arm.json', None)  # T-1181: one remote event fired on the nth issue GET, new ids POST or claims POST
if arm and ((arm['on'] == 'issue-get' and method == 'GET' and m)
            or (arm['on'] == 'ids-post' and method == 'POST' and rest == '/git/refs'
                and (body or {}).get('ref', '').startswith('refs/sdlc/ids/') and body['ref'] not in refs)
            or (arm['on'] == 'claims-post' and method == 'POST' and rest == '/git/refs'  # T-1230
                and (body or {}).get('ref', '').startswith('refs/sdlc/claims/'))):
    arm['seen'] = arm.get('seen', 0) + 1
    if arm['seen'] < arm.get('nth', 1):
        save('arm.json', arm)
    else:
        os.remove(os.path.join(d, 'arm.json'))
        if arm['do'] == 'edit':
            issues[0]['body'] += arm['text']
            save('issues.json', issues)
        elif arm['do'] == 'refuse':  # T-1184: a refused POST; with peer, another worktree swaps the local ref first
            if arm.get('peer'):
                import subprocess
                genv = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
                g = ['git', '-C', arm['peer']]
                subprocess.run(g + ['update-ref', '-d', body['ref']], env=genv, check=True)
                blob = subprocess.run(g + ['hash-object', '-w', '--stdin'], env=genv, input='worker B\n',
                                      capture_output=True, text=True, check=True).stdout.strip()
                subprocess.run(g + ['update-ref', body['ref'], blob, ''], env=genv, check=True)
                save('peer-blob', blob)
            die(arm.get('text', 'gh: refused (HTTP 403)'))
        elif arm['do'] == 'lost':  # T-1185: the POST is applied, then its response is lost
            refs[body['ref']] = body['sha']
            save('refs.json', refs)
            die('gh: Bad Gateway (HTTP 502)')
        else:
            save('fail-issue-get', 1)
# T-1185: every DELETE of an id ref (T-1230: of a deny['kind'] ref) answers deny['text']; drop: absent first
deny = load('deny-delete.json', None)
if deny and method == 'DELETE' and rest.startswith('/git/refs/sdlc/%s/' % deny.get('kind', 'ids')):
    if deny.get('drop'):
        refs.pop('refs/' + rest[len('/git/refs/'):], None)
        save('refs.json', refs)
    die(deny['text'])
if m and method == 'PATCH' and os.path.exists(os.path.join(d, 'fail-patch')):  # T-1230
    die('gh: patch refused (HTTP 403)')
if m and method == 'GET' and os.path.exists(os.path.join(d, 'fail-issue-get')):
    die('gh: Bad Gateway (HTTP 502)')
if method != 'GET' and '/labels' in rest and os.path.exists(os.path.join(d, 'fail-labels')):  # T-1322
    die('gh: label refused\nsecond line (HTTP 403)')
lab = re.fullmatch(r'(?:/issues/(\d+))?/(labels|events)(?:/(.+))?', rest)
if lab:  # T-1322
    num, kind, name = lab.group(1), lab.group(2), (lab.group(3) or '').replace('%3A', ':')
    known = load('labels.json', {})
    hit = [x for x in issues if x['number'] == int(num or 0)]
    if num and not hit:
        die('gh: Not Found (HTTP 404)')
    names = [x['name'] for x in hit[0]['labels']] if hit else []
    if kind == 'events' and method == 'GET':
        per, page = int(q.get('per_page', 30)), int(q.get('page', 1))
        out(load('events.json', {}).get(num, [])[(page - 1) * per:page * per])
    elif not num and method == 'POST' and body['name'] not in known:
        known[body['name']] = body
        save('labels.json', known)
        out(body)
    elif num and method == 'POST':
        set_labels(hit[0], names + [x for x in body['labels'] if x not in names])
        save('issues.json', issues)
        out(hit[0]['labels'])
    elif num and method == 'DELETE' and name in names:
        set_labels(hit[0], [x for x in names if x != name])
        save('issues.json', issues)
        out(hit[0]['labels'])
    else:
        die('gh: Validation Failed (HTTP 422)' if method == 'POST' else 'gh: Not Found (HTTP 404)')
elif rest == '' and method == 'GET':
    out({'full_name': 'o/r', 'default_branch': 'main', 'owner': {'login': 'o'}})
elif rest == '/git/ref/heads/main' and method == 'GET':
    if os.path.exists(os.path.join(d, 'fail-head')):  # T-1185: the read before a POST fails, so no POST is sent
        die('gh: Bad Gateway (HTTP 502)')
    out({'ref': 'refs/heads/main', 'object': {'sha': 'c0ffee' * 6 + 'c0ff'}})
elif rest == '/git/refs' and method == 'POST':
    ref = body.get('ref') or ''
    if not ref.startswith('refs/') or ref.count('/') < 2:
        die('gh: Reference name is invalid (HTTP 422)')
    if ref in refs:
        out({'message': 'Reference already exists', 'status': '422'})
        die('gh: Reference already exists (HTTP 422)')
    refs[ref] = body.get('sha')
    save('refs.json', refs)
    out({'ref': ref, 'object': {'sha': body.get('sha')}})
elif rest.startswith('/git/refs/') and method == 'DELETE':
    ref = 'refs/' + rest[len('/git/refs/'):]
    if ref not in refs:
        die('gh: Reference does not exist (HTTP 422)')
    del refs[ref]
    save('refs.json', refs)
elif rest == '/issues' and method == 'GET':
    want = [x for x in q.get('labels', '').split(',') if x]
    state = q.get('state', 'open')
    rows = [x for x in issues if (state == 'all' or x['state'] == state)
            and all(w in [lab['name'] for lab in x['labels']] for w in want)]
    per, page = int(q.get('per_page', 30)), int(q.get('page', 1))
    out(rows[(page - 1) * per:page * per])
elif rest == '/issues' and method == 'POST':
    n = len(issues) + 1
    it = {'number': n, 'title': body.get('title'), 'body': body.get('body') or '', 'state': 'open',
          'state_reason': None, 'labels': [], 'html_url': 'https://github.com/o/r/issues/%d' % n}
    set_labels(it, body.get('labels') or [])
    issues.append(it)
    save('issues.json', issues)
    out(it)
elif m and method in ('GET', 'PATCH'):
    hit = [x for x in issues if x['number'] == int(m.group(1))]
    if not hit:
        die('gh: Not Found (HTTP 404)')
    it = hit[0]
    if method == 'PATCH':
        for k in ('title', 'state', 'state_reason'):
            if k in body:
                it[k] = body[k]
        if 'body' in body and not os.path.exists(os.path.join(d, 'drop-body')):
            it['body'] = body['body']
        if 'labels' in body:
            set_labels(it, body['labels'])
        save('issues.json', issues)
    out(it)
else:
    die('fake gh: unexpected ' + ' '.join(a), 3)
'''

# T-1184: reference-transaction hooks for the close cases (@DATA@ is the fake gh dir, @PEER@ the peer worktree).
# PEER_HOOK: right after a delete of refs/sdlc/ids/T-0002 commits, the peer worktree reserves it (create only).
PEER_HOOK = r'''import os, subprocess, sys
from pathlib import Path
d, ref = Path(r'@DATA@'), 'refs/sdlc/ids/T-0002'
lines = sys.stdin.read().splitlines()
if sys.argv[1] == 'committed':
    for line in lines:
        old, new, key = line.split()
        if key != ref or new.strip('0'):
            continue
        with (d / 'events').open('a') as f:
            print('deleted', old, file=f)
        if not (d / 'reacquired').exists():
            env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
            peer = ['git', '-C', r'@PEER@']
            blob = subprocess.run(peer + ['hash-object', '-w', '--stdin'], env=env, input='worker B\n',
                                  capture_output=True, text=True, check=True).stdout.strip()
            (d / 'reacquired').write_text(blob)
            subprocess.run(peer + ['update-ref', ref, blob, ''], env=env, check=True)
'''
# REFUSE_HOOK: while a refuse-delete file exists, every delete of refs/sdlc/ids/T-0002 fails (prepared, exit 1).
REFUSE_HOOK = r'''import sys
from pathlib import Path
d, ref = Path(r'@DATA@'), 'refs/sdlc/ids/T-0002'
rows = [ln.split() for ln in sys.stdin.read().splitlines()]
if sys.argv[1] == 'prepared' and (d / 'refuse-delete').exists() and any(
        k == ref and not new.strip('0') for _, new, k in rows):
    with (d / 'events').open('a') as f:
        print('refused', file=f)
    sys.exit(1)
'''

# Observed red: (name, file, live text, mutated text). The ticket_issues.py texts are built from two parts so this
# table never holds the live text it replaces.
MUTANTS = [
    ('claim-race', 'ticket_issues.py', 'return False  # held: ' + 'another session holds ref',
     'return True  # held: ' + 'another session holds ref'),
    ('outcome-loss', 'tickets.py', 'if why:  # read-' + 'back', 'if False:  # read-back'),
    ('close-remote-plan', 'tickets.py', 'elif got_text is not raw:', 'elif False:'),
    ('close-plan-conflict', 'tickets.py', '            need(note)\n', '            pass\n'),
    ('gh-issue', 'ticket_issues.py', "['gh', " + "'api'", "['gh', " + "'issue'"),
    ('closed-dep', 'tickets.py', 'out += closed  # closed-dep', 'out += []  # closed-dep'),
    ('unnumbered', 'tickets.py', "SLUG_RE.fullmatch(name[1:]) and name[:1] == '.':  # closed: .<slug> too",
     "False:  # closed: .<slug> too"),
    ('hand-closed', 'tickets.py', "m['status'] = label if label in ('done', 'dropped') else (",
     "m['status'] = label if label else ("),
    ('close-reservation-edit', 'tickets.py',
     "if ti.normalize(now.get('body')) != ti.normalize(guarded.get('body')):  # final read (T-1181)",
     'if False:  # final read disabled'),
    ('cloud-refuse', 'ticket_issues.py', "if method != 'GET' and os.path.exists(os.path.join(d, " + "'cloud')):",
     "if False:"),
    ('close-peer-reacquire', 'tickets.py', "p = git('update-ref', '-d', ref, " + "oid)",
     "p = git('update-ref', '-d', ref)"),  # T-1184: a delete by name drops the peer's replacement
    ('close-release-fail', 'tickets.py', 'if left:  # T-1184: advance only ' + 'after a confirmed release',
     'if False:  # advance after a failed release'),
    ('close-remote-release', 'ticket_issues.py', 'if not (e.status == 422 ' + 'and ABSENT_TEXT in str(e)):',
     'if e.status not in (404, 422):'),  # T-1185: any 422 or 404 read as absent
    ('close-lost-post', 'tickets.py', "entry['remote'] = " + "'unknown'", 'pass'),  # T-1185: a lost POST read as refused
    ('close-lost-post', 'tickets.py', "if e['remote'] == 'unknown':  # never " + 'deleted',
     'if False:  # deleted'),  # T-1185: a speculative DELETE of a ref this attempt may not own
    ('close-lost-post', 'ticket_issues.py', 'data, write = None, ' + "method != 'GET'",
     'data, write = None, True'),  # T-1185: a failed read before the POST taken for a lost POST
    ('release-claim-ref', 'tickets.py', 'if holds_no_claim(theirs) and ' + 'holds_no_claim(mine)',
     'if holds_no_claim(mine)'),  # T-1230: a claim the issue names read as a leftover ref
    ('release-claim-ref', 'tickets.py', "    release_ref(root, name, tid, n, f'the " + "local handoff",
     "    issue_store(root).delete_ref(cref); (f'the local handoff"),  # T-1230: the bare gh error
    ('close-claim-ref', 'tickets.py', '        except Fail as e:  # T-1230: the issue ' + 'is closed',
     '        except ZeroDivisionError as e:  # the issue is closed'),  # T-1230: close stops half done
    ('claim-post', 'ticket_issues.py', 'if e.status == 422 and ' + 'EXISTS_TEXT in str(e):',
     'if e.status == 422:'),  # T-1230: any 422 read as held
    ('claim-post', 'tickets.py', '                kept = ' + 'claim_left(cref, x)', '                pass'),
]

CASES = ('new', 'list', 'push', 'push-guard', 'claim', 'claim-stale-mirror', 'claim-race', 'release', 'close',
         'outcome-loss', 'roadmap', 'check', 'promote', 'file-store', 'closed-dep', 'claim-handover', 'close-ticket',
         'check-stale-block', 'migrate-dry', 'migrate-apply', 'migrate-rerun', 'unnumbered', 'hand-closed', 'cloud-refuse',
         'close-remote-plan', 'close-plan-conflict', 'close-local-edit', 'close-reservation-edit',
         'close-peer-reacquire', 'close-release-fail', 'close-remote-release', 'close-lost-post', 'release-claim-ref',
         'close-claim-ref', 'claim-post', 'source-check', 'source-claim', 'source-files', 'source-warn', 'source-shared', 'label-look',
         'mark', 'issues-claimed')

# T-1322: one row per rule of the label status:claimed on plain issues. Its cases have their own fake remotes, so a copy
# runs only `new` and the case the row names.
LABEL_MUTANTS = [
    ('source-check', 'tickets.py',
     "        if 'source_issues' in m:  # T-1322\n",
     '        if False:\n'),
    ('source-check', 'tickets.py',
     "if not isinstance(m['source_issues'], list):",
     'if False:'),
    ('source-check', 'tickets.py',
     "for x in m['source_issues'] if not ISSUE_NO_RE.fullmatch(x)]",
     "for x in m['source_issues'] if False]"),
    ('source-check', 'tickets.py',
     "ISSUE_NO_RE = re.compile(r'[1-9][0-9]*')",
     "ISSUE_NO_RE = re.compile(r'[0-9]+')"),
    ('source-files', 'tickets.py',
     "    if not labels_allowed(root):\n        return ''\n",
     ''),
    ('source-files', 'tickets.py',
     "== 'github' or _config_last(root, ISSUE_LABELS_RE) == 'on'",
     "== 'github'"),
    ('source-files', 'tickets.py',
     "_config_last(root, ISSUE_LABELS_RE) == 'on'",
     '_config_last(root, ISSUE_LABELS_RE)'),
    ('source-files', 'tickets.py',
     "if args[0] in (s, m.get('id'))), {})",
     "if args[0] == m.get('id')), {})"),
    ('mark', 'tickets.py',
     "return config_ticket_store(root) == 'github' or _config_last(root, ISSUE_LABELS_RE)",
     'return _config_last(root, ISSUE_LABELS_RE)'),
    ('source-claim', 'tickets.py',
     "return 0, out + label_sources(root, m, cmd), ''",
     "return 0, out, ''"),
    ('source-claim', 'tickets.py',
     " + label_sources(root, meta, 'close')\n",
     '\n'),
    ('source-claim', 'tickets.py',
     "if args[0] in (s, m.get('id'))), {})",
     "if args[0] in (s, m.get('id'))))"),
    ('source-claim', 'tickets.py',
     "why = unmarkable(it) or ('is closed' if on and closed else None)",
     "why = 'is closed' if on and closed else None"),
    ('source-claim', 'tickets.py',
     "('is closed' if on and closed else None)",
     'None'),
    ('source-claim', 'tickets.py',
     "('is closed' if on and closed else None)",
     "('is closed' if closed else None)"),
    ('source-claim', 'tickets.py',
     '            if not closed:\n',
     '            if True:\n'),
    ('source-claim', 'tickets.py',
     "if cmd == 'close' and still:",
     'if still:'),
    ('source-claim', 'tickets.py',
     "if cmd == 'close' and still:",
     'if False:'),
    ('source-warn', 'tickets.py',
     '        except Fail as e:\n            warns',
     '        except ZeroDivisionError as e:\n            warns'),
    ('source-warn', 'tickets.py',
     '        except Fail as e:\n            warns',
     '        except ti.GhError as e:\n            warns'),
    ('source-warn', 'tickets.py',
     '{" ".join(str(e).split())}; {ti.',
     '{e}; {ti.'),
    ('source-shared', 'tickets.py',  # T-1330, to the row of cee's claim
     '            if held:\n',
     '            if False:\n'),
    ('source-shared', 'tickets.py',
     "others.get(n, ()))",
     "sorted({x for v in others.values() for x in v}))"),
    ('source-shared', 'tickets.py',
     '                if others is None:\n',
     '                if True:\n'),
    ('source-shared', 'tickets.py',
     "for _, x in ticket_set(root, layout_paths(root).tickets):\n        tid, state",
     "for _, x in load(layout_paths(root).tickets):\n        tid, state"),
    ('source-shared', 'tickets.py',
     "        if tid == m.get('id'):  # GitHub's",
     "        if False:  # GitHub's"),
    ('source-shared', 'tickets.py',
     "if state == 'claimed' and x.get('claimed_by') or git",
     "if True or git"),
    ('source-shared', 'tickets.py',
     "if state == 'claimed' and x.get('claimed_by') or git",
     "if state == 'claimed' or git"),
    ('source-shared', 'tickets.py',
     "if state == 'claimed' and x.get('claimed_by') or git",
     "if x.get('claimed_by') or git"),
    ('source-shared', 'tickets.py',
     " or git and ref_read(git, CLAIM_REFS + tid)[0]:\n                named",
     ":\n                named"),
    ('source-shared', 'tickets.py',
     "git = None if config_ticket_store(root) == 'github' else ref_git(root)\n    named",
     "git = ref_git(root)\n    named"),
    ('source-shared', 'tickets.py',
     "f'stays for {held}' if held else ",
     "'' if False else "),
    ('source-shared', 'tickets.py',
     '            if not on:\n                if others',
     '            if True:\n                if others'),
    ('source-shared', 'tickets.py',
     '    if kept:\n',
     '    if False:\n'),
    ('source-warn', 'tickets.py',
     'for x in v if ISSUE_NO_RE.fullmatch(x)]',
     'for x in v]'),
    ('source-warn', 'tickets.py',
     ' if isinstance(v, list) else []\n',
     '\n'),
    ('source-warn', 'ticket_issues.py',
     '        except GhErr' + 'or:\n            pass\n',
     '        except ZeroDivisionError:\n            pass\n'),
    ('label-look', 'ticket_issues.py',
     '        if CLAIMED_LABEL not ' + 'in labels:\n            return\n',
     ''),
    ('label-look', 'ticket_issues.py',
     'dict(CLAIMED_LOOK, ' + 'name=CLAIMED_LABEL)',
     'dict(name=CLAIMED_LABEL)'),
    ('label-look', 'ticket_issues.py',
     '        self.look_cla' + 'imed([CLAIMED_LABEL])\n',
     '        pass\n'),
    ('label-look', 'ticket_issues.py',
     '        self.look' + '_claimed(labels)\n',
     ''),
    ('label-look', 'ticket_issues.py',
     '        self.look_claimed(f' + "ields.get('labels') or [])\n",
     ''),
    ('mark', 'tickets.py',
     '    if not labels_allowed(root):\n        raise',
     '    if False:\n        raise'),
    ('mark', 'tickets.py',
     '    if not ISSUE_NO_RE.fullmatch(ref):',
     "    if not ref.isdigit() and '/' not in ref:"),
    ('mark', 'tickets.py',
     "    if issue.get('pull_request'):\n",
     '    if False:\n'),
    ('mark', 'tickets.py',
     ' if tid else None\n\n\ndef set_mark',
     ' if False else None\n\n\ndef set_mark'),
    ('mark', 'tickets.py',
     ' and {ti.TICKET_LABEL, tid} & set(ti.label_names(issue)) else None',
     ' else None'),
    ('mark', 'tickets.py',
     '{ti.TICKET_LABEL, tid} &',
     '{tid} &'),
    ('mark', 'tickets.py',
     '{ti.TICKET_LABEL, tid} &',
     '{ti.TICKET_LABEL} &'),
    ('mark', 'tickets.py',
     'if ID_RE.fullmatch(tid) and {ti.',
     'if {ti.'),
    ('mark', 'tickets.py',
     "    why = unmarkable(it) or ('is closed' if it.get('state') != 'open' else None)",
     '    why = unmarkable(it)'),
    ('mark', 'tickets.py',
     "    why = unmarkable(it) or ('is closed' if it.get('state') != 'open' else None)",
     "    why = 'is closed' if it.get('state') != 'open' else None"),
    ('mark', 'tickets.py',
     '    if (ti.CLAIMED_LABEL in ti.label_names(issue)) is on:\n        return False\n',
     ''),
    ('mark', 'tickets.py',
     "p.add_argument('state', choices=('claimed', 'free'))",
     "p.add_argument('state')"),
    ('issues-claimed', 'tickets.py',
     'ms = [issue_meta(it)] if ticket_of(it) else named[n]',
     'ms = named[n]'),
    ('issues-claimed', 'tickets.py',
     'ms = [issue_meta(it)] if ticket_of(it) else named[n]',
     'ms = [issue_meta(it)] if ticket_of(it) else []'),
    ('issues-claimed', 'tickets.py',
     "if any(m.get('status') == 'claimed' and m.get('claimed_by') for m in ms):",
     'if False:'),
    ('issues-claimed', 'tickets.py',
     "m.get('status') == 'claimed' and m.get('claimed_by') for m in ms",
     "m.get('claimed_by') for m in ms"),
    ('issues-claimed', 'tickets.py',
     "m.get('status') == 'claimed' and m.get('claimed_by') for m in ms",
     "m.get('status') == 'claimed' for m in ms"),
    ('issues-claimed', 'tickets.py',
     "in sorted(st.labelled(ti.CLAIMED_LABEL), key=lambda i: i['number'])",
     'in st.labelled(ti.CLAIMED_LABEL)'),
    ('issues-claimed', 'tickets.py',
     'st.labelled(ti.CLAIMED_LABEL), key',
     "st.labelled(ti.CLAIMED_LABEL, 'all'), key"),
    ('issues-claimed', 'tickets.py',
     "return '\\n'.join(rows) or 'none'\n\n\ndef cmd_list",
     "return '\\n'.join(rows)\n\n\ndef cmd_list"),
    ('issues-claimed', 'tickets.py',
     "p.add_argument('--claimed', action='store_true', required=True,",
     "p.add_argument('--claimed', action='store_true',"),
    ('issues-claimed', 'ticket_issues.py',
     "if e.get('event')" + " == 'labeled' and",
     "if e.get('label') and"),
    ('issues-claimed', 'ticket_issues.py',
     "e.get('event') == 'labeled' and e" + "['label']['name'] == CLAIMED_LABEL",
     "e.get('event') == 'labeled'"),
    ('issues-claimed', 'ticket_issues.py',
     '            if len(data) < PA' + 'GE:\n                return at\n',
     '            return at\n'),
    ('source-warn', 'tickets.py',
     '{", ".join(done)}\'] if done else []',
     '{", ".join(done)}\'] if True else []'),
    ('source-claim', 'tickets.py',
     "if args[0] in (s, m.get('id'))), {})",
     'if args[0] == s), {})'),
    ('issues-claimed', 'tickets.py',
     "for m in ms) or 'no ticket'",
     'for m in ms)'),
    ('issues-claimed', 'tickets.py',
     "{who} {' '.join(str(it.get('title') or '').split())[:120]}",
     "{who} {' '.join(str(it.get('title') or '').split())}"),
    ('issues-claimed', 'tickets.py',
     "{who} {' '.join(str(it.get('title') or '').split())[:120]}",
     "{who} {str(it.get('title') or '')[:120]}"),
]


def case_env(parent, tmp):
    # A newer install adds a warning even with SDLC_ALLOW_STALE_PLUGIN. Keep that real warning out of fixture stderr.
    env = {k: v for k, v in parent.items() if k not in ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE')}
    env.update(PATH=f"{tmp / 'bin'}{os.pathsep}{parent.get('PATH', '')}", FAKE_GH_DIR=str(tmp / 'gh'),
               SDLC_ALLOW_STALE_PLUGIN='1', SDLC_PLUGIN_CACHE=str(tmp / 'empty-cache'))
    return env


def run_cases(here, emit, only=None, catalog=None):
    """Run every case (or those in only) against the tickets.py and proposals.py in here; return the failure lines."""
    fails = []
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        bindir, data = tmp / 'bin', tmp / 'gh'
        bindir.mkdir()
        data.mkdir()
        gh = bindir / 'gh'
        gh.write_text(FAKE_GH)
        gh.chmod(0o755)
        env = case_env(os.environ, tmp)

        def new_root(name, store=True):
            if catalog is not None:
                return
            top = tmp / name
            top.mkdir()
            subprocess.run(['git', 'init', '-q', str(top)], check=True, env=env)
            r = top / '.sdlc'
            r.mkdir()
            (r / 'config').write_text('ticket_root: tickets\nticket_folders: numbered\n'
                                      + ('ticket_store: github\nticket_repo: o/r\n' if store else ''))
            return r

        def tk(r, *args):
            p = subprocess.run([sys.executable, str(here / 'tickets.py'), '--root', str(r), *args], cwd=str(r.parent),
                               env=env, capture_output=True, text=True)
            return p.returncode, p.stdout, p.stderr

        def issues():
            try:
                return json.loads((data / 'issues.json').read_text())
            except FileNotFoundError:
                return []

        def issue(n):
            return next(i for i in issues() if i['number'] == n)

        def refs():
            try:
                return json.loads((data / 'refs.json').read_text())
            except FileNotFoundError:
                return {}

        def calls():
            p = data / 'calls.log'
            return [ln for ln in p.read_text().splitlines() if ln.strip()] if p.exists() else []

        def handoff(r, name):
            return r / 'tickets' / name / 'handoff.md'

        def need(cond, detail):
            if not cond:
                raise AssertionError(detail)

        def case(name, fn, group=None):
            if catalog is not None:
                catalog.append((name, group or name))
                return
            if only is not None and name not in only:
                return
            try:
                fn()
            except AssertionError as e:
                fails.append(f'case {name}: {e}')
                return
            except Exception as e:  # a crashed case is a failed case
                fails.append(f'case {name}: exception {e!r}')
                return
            emit(f'case {name} ok')

        A, B = new_root('a'), new_root('b')

        def c_new():
            rc, out, err = tk(A, 'new', 'feature', 'alpha', 'Alpha ticket')
            need(rc == 0, (rc, out, err))
            lines = out.strip().splitlines()
            need(lines[0] == 'T-0001 #1 https://github.com/o/r/issues/1', lines)
            need(lines[-1].endswith('0001-alpha/handoff.md'), lines)
            it = issue(1)
            need(it['title'] == 'T-0001: Alpha ticket', it['title'])
            need(sorted(label_names(it)) == sorted(['ticket', 'T-0001', 'status:proposed', 'size:L2', 'priority:P2',
                                                   'type:feature']), label_names(it))
            need('slug: alpha' in it['body'] and ISSUE_KEY + ':' not in it['body'], it['body'])
            need(f'{ISSUE_KEY}: 1\n' in handoff(A, '0001-alpha').read_text(), 'no issue line in the local handoff')
            need('refs/sdlc/ids/T-0001' in refs(), refs())
            rc, out, err = tk(A, 'new', 'feature', 'beta', 'Beta ticket')
            need(rc == 0 and out.startswith('T-0002 #2 '), (rc, out, err))
        case('new', c_new, 'store')

        def c_list():
            for r in (A, B):
                rc, out, err = tk(r, 'list')
                need(rc == 0 and out.splitlines() == ['T-0001 proposed L2 P2 #1 Alpha ticket',
                                                      'T-0002 proposed L2 P2 #2 Beta ticket'], (r.parent.name, rc, out, err))
        case('list', c_list, 'store')

        def c_push():
            h = handoff(A, '0002-beta')
            t = h.read_text()
            t = t.replace('One or two sentences: the outcome, not the method.', 'Beta goal text.', 1)
            t = set_value(set_value(t, 'status', 'ready'), 'depends', '[T-0001]')
            h.write_text(t)
            rc, out, err = tk(A, 'push', 'T-0002')
            need(rc == 0, (rc, out, err))
            it = issue(2)
            need('Beta goal text.' in it['body'] and 'depends: [T-0001]' in it['body'], it['body'])
            need('status:ready' in label_names(it) and 'status:proposed' not in label_names(it), label_names(it))
            need(' push ' in (A / 'INSTRUCTIONS.md').read_text() if (A / 'INSTRUCTIONS.md').exists()
                 else ' push ' in (A / 'AGENTS.md').read_text(), 'router text has no push step')
        case('push', c_push, 'store')

        def c_push_guard():
            h = handoff(A, '0001-alpha')
            before, it = h.read_text(), issue(1)
            h.write_text(set_value(before, 'status', 'claimed'))
            rc, out, err = tk(A, 'push', 'T-0001')
            need(rc == 1 and 'claim' in err, (rc, out, err))
            need(issue(1) == it, 'issue #1 changed')
            h.write_text(before)
        case('push-guard', c_push_guard, 'store')

        def c_claim():
            need(not (B / 'tickets').exists() or not any((B / 'tickets').iterdir()), 'root B already has folders')
            rc, out, err = tk(B, 'claim', 'T-0002', '--by', 'bee')
            need(rc == 0, (rc, out, err))
            t = handoff(B, '0002-beta').read_text()
            need('status: claimed' in t and 'claimed_by: bee ' in t and f'{ISSUE_KEY}: 2' in t, t)
            need('Beta goal text.' in t, 'the local handoff lacks the issue text')
            need(not (B / 'tickets' / '0001-alpha').exists(), 'claim wrote the dependency folder')
            it = issue(2)
            need('status:claimed' in label_names(it) and 'claimed_by: bee ' in it['body'], (label_names(it), it['body']))
            need('refs/sdlc/claims/T-0002' in refs(), refs())
        case('claim', c_claim, 'store')

        def c_claim_stale_mirror():
            h = handoff(A, '0001-alpha')
            t = h.read_text().replace('One or two sentences: the outcome, not the method.', 'Unpushed edit.', 1)
            h.write_text(t)
            it, rf = issue(1), refs()
            rc, out, err = tk(A, 'claim', 'T-0001', '--by', 'ay')
            need(rc == 1 and 'push' in err, (rc, out, err))
            need(issue(1) == it and refs() == rf and h.read_text() == t, 'claim wrote something')
            h.write_text(set_value(t, 'status', 'ready'))
            rc, out, err = tk(A, 'push', 'T-0001')
            need(rc == 0 and 'status:ready' in label_names(issue(1)), (rc, out, err))
        case('claim-stale-mirror', c_claim_stale_mirror, 'store')

        def c_claim_race():
            rf = refs()
            rf['refs/sdlc/claims/T-0001'] = 'c0ffee' * 6 + 'c0ff'
            (data / 'refs.json').write_text(json.dumps(rf))
            it = issue(1)
            need('status:ready' in label_names(it), label_names(it))
            rc, out, err = tk(B, 'claim', 'T-0001', '--by', 'bee')
            need(rc == 1 and 'already claimed (remote refs/sdlc/claims/T-0001)' in err, (rc, out, err))
            need(issue(1) == it, 'issue #1 changed')
            need(not (B / 'tickets' / '0001-alpha').exists(), 'the local handoff was written')
            del rf['refs/sdlc/claims/T-0001']
            (data / 'refs.json').write_text(json.dumps(rf))
        case('claim-race', c_claim_race, 'store')

        def c_release():
            rc, out, err = tk(B, 'release', 'T-0002')
            need(rc == 0, (rc, out, err))
            it = issue(2)
            need('status:ready' in label_names(it) and 'claimed_by:' not in it['body'], (label_names(it), it['body']))
            need('refs/sdlc/claims/T-0002' not in refs(), refs())
            need('status: ready' in handoff(B, '0002-beta').read_text(), 'local status not ready')
        case('release', c_release, 'store')

        def c_close():
            rc, out, err = tk(B, 'close', '0002-beta', '--reason', 'selftest work finished here')
            need(rc == 0, (rc, out, err))
            it = issue(2)
            need(it['state'] == 'closed' and it['state_reason'] == 'completed', (it['state'], it['state_reason']))
            need('\n## Outcome' in it['body'] and 'status:done' in label_names(it), (label_names(it), it['body']))
            need((B / 'tickets' / '.0002-beta' / 'handoff.md').is_file(), 'no closed dot folder')
        case('close', c_close, 'store')

        def c_outcome_loss():
            h = handoff(A, '0001-alpha')
            before, it = h.read_text(), issue(1)
            (data / 'drop-body').write_text('')
            try:
                rc, out, err = tk(A, 'close', '0001-alpha', '--reason', 'selftest work finished here')
            finally:
                (data / 'drop-body').unlink()
            need(rc == 1 and 'lost the ## Outcome' in err, (rc, out, err))
            need(issue(1)['state'] == 'open' and label_names(issue(1)) == label_names(it), 'issue #1 changed state')
            need(h.read_text() == before, 'the local handoff changed')
        case('outcome-loss', c_outcome_loss, 'store')

        def c_roadmap():
            rc, out, err = tk(B, 'roadmap')
            need(rc == 0, (rc, out, err))
            text = (B / 'roadmap.md').read_text()
            need('(https://github.com/o/r/issues/1)' in text and 'T-0002 |' not in text, text)
            need('Closed: 1 done, 0 dropped' in text, text)
        case('roadmap', c_roadmap, 'store')

        def c_check():
            rm = B / 'roadmap.md'
            rm.write_text(rm.read_text() + 'a line another session would not see\n')
            rc, out, err = tk(B, 'check')
            need(rc == 0 and out.startswith('ok: 2 tickets (issue store)'), (rc, out, err))
            (data / 'fail').write_text('')
            try:
                rc, out, err = tk(B, 'check')
            finally:
                (data / 'fail').unlink()
            need(rc == 1 and 'issue store unreachable' in err, (rc, out, err))
        case('check', c_check, 'store')

        def c_promote():
            s = A
            for rel, text in (('a/step-1/verifier-L1.md', '## Verdict\nfail\n'),
                              ('a/step-1/verifier-L1-2.md', '## Verdict\nfail\n'),
                              ('evals/0000-ok.md', PROPOSAL_EVAL)):
                p = s / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(text)

            def pr(*args):
                p = subprocess.run([sys.executable, str(here / 'proposals.py'), '--root', str(s),
                                    '--plugin', str(here.parent), *args], cwd=str(s.parent), env=env,
                                   capture_output=True, text=True)
                return p.returncode, p.stdout, p.stderr
            rc, out, err = pr('scan')
            need(rc == 0, ('scan', rc, out, err))
            rc, out, err = pr('accept', 'P-0001', '--eval', str(s / 'evals' / '0000-ok.md'))
            need(rc == 0, ('accept', rc, out, err))
            prop = next((s / 'proposals').glob('*/proposal.md')).read_text()
            change = prop.split('## Proposed change', 1)[1].strip()
            rc, out, err = pr('promote', 'P-0001')
            need(rc == 0 and 'promoted P-0001 as T-0003' in out, ('promote', rc, out, err))
            it = issue(3)
            need(change.splitlines()[0] in it['body'] and 'From proposal P-0001' in it['body'], it['body'])
        case('promote', c_promote, 'store')

        def c_file_store():
            (data / 'calls.log').write_text('')
            F = new_root('f', store=False)
            rc, out, err = tk(F, 'new', 'chore', 'local-only', 'Local only')
            need(rc == 0 and out.strip().endswith('0001-local-only/handoff.md'), (rc, out, err))
            rc, out, err = tk(F, 'list')
            need(rc == 0 and out.strip() == 'T-0001 proposed L2 P2 - Local only', (rc, out, err))
            rc, out, err = tk(F, 'claim', 'T-0001', '--by', 'eff')
            need(rc == 0, (rc, out, err))
            rc, out, err = tk(F, 'close', '0001-local-only', '--reason', 'selftest work finished here')
            need(rc == 0, (rc, out, err))
            rc, out, err = tk(F, 'push', 'T-0001')
            need(rc == 1 and 'push needs ticket_store: github; nothing written' in err, (rc, out, err))
            need(calls() == [], calls())
        case('file-store', c_file_store, 'store')

        # Cases after file-store use roots A and B and two fresh roots, C and D; ids are read, never pinned.
        made = {}  # name -> (id, issue number, folder) from root A's `new`

        def make(name, title):
            rc, out, err = tk(A, 'new', 'feature', name, title)
            need(rc == 0, (name, rc, out, err))
            lines = out.strip().splitlines()
            tid, num = lines[0].split()[:2]
            made[name] = (tid, int(num.lstrip('#')), Path(lines[-1]).parent.name)
            return made[name]

        def folder_with(r, tid):
            return next((p.parent.name for p in sorted((r / 'tickets').glob('*/handoff.md'))
                         if re.search(rf'^id:[ \t]*{tid}[ \t]*$', p.read_text(), re.M)), None)

        def ticket_ids():
            return [int(i[2:]) for i in map(issue_id, issues()) if i]

        def c_closed_dep():
            gid, _, gname = make('gamma', 'Gamma ticket')
            did, _, dname = make('delta', 'Delta ticket')
            h = handoff(A, gname)
            h.write_text(set_value(h.read_text(), 'status', 'ready'))
            h = handoff(A, dname)
            t = h.read_text().split('\n## Goal', 1)[0]
            t += ('\n## Goal\nDelta goal text.\n\n## Intent\n- Do: build delta.\n- Non-goals: none.\n'
                  '- Done when: delta works.\n\n## Context\nDelta context text.\n\n## Constraints\nNone\n')
            h.write_text(set_value(set_value(t, 'status', 'ready'), 'depends', f'[{gid}]'))
            for tid in (gid, did):
                rc, out, err = tk(A, 'push', tid)
                need(rc == 0, ('push', tid, rc, out, err))
            rc, out, err = tk(A, 'close', gname, '--reason', 'selftest work finished here')
            need(rc == 0, ('close', rc, out, err))
            for args in (('check',), ('roadmap',), ('claim', did, '--by', 'bee')):
                rc, out, err = tk(B, *args)
                need(rc == 0, (args, rc, out, err))
            bname = folder_with(B, did)
            need(bname and f'depends: [{gid}]' in handoff(B, bname).read_text(), bname)
            need(folder_with(B, gid) is None and not any('gamma' in p.name for p in (B / 'tickets').iterdir()),
                 'root B has a gamma folder')
            rc, out, err = tk(B, 'list')
            need(rc == 0 and not any(ln.startswith(gid + ' ') for ln in out.splitlines()), (rc, out, err))
        case('closed-dep', c_closed_dep, 'store')

        C, D = new_root('c'), new_root('d')

        def c_claim_handover():
            did, n, _ = made['delta']
            rc, out, err = tk(C, 'claim', did, '--by', 'cee', '--handover', '--reason', 'selftest session ended')
            need(rc == 0, (rc, out, err))
            need(f'refs/sdlc/claims/{did}' in refs(), refs())
            it = issue(n)
            need('claimed_by: cee ' in it['body'] and 'status:claimed' in label_names(it), (label_names(it), it['body']))
            cname = folder_with(C, did)
            need(cname and 'claimed_by: cee' in handoff(C, cname).read_text(), cname)
        case('claim-handover', c_claim_handover, 'store')

        def c_close_ticket():
            make('epsilon', 'Epsilon ticket')
            did, n, _ = made['delta']
            cname = folder_with(C, did)
            need(cname, 'root C has no delta folder')
            (C / 'tickets' / cname / 'filer-L1.md').write_text(
                '## Warnings\nNone\n\n## PR title\nx\n\n## Follow-ups\n- decide: Split the widget loader in two\n')
            top, before = max(ticket_ids()), {i['number'] for i in issues()}
            rc, out, err = tk(C, 'close', cname, '--filer', '--dry-run')
            need(rc == 0 and out.strip().splitlines()[-1].startswith('expect '), ('dry run', rc, out, err))
            digest = out.strip().splitlines()[-1].split(' ', 1)[1]
            rc, out, err = tk(C, 'close', cname, '--filer', '--ticket', '1', '--expect', digest)
            need(rc == 0, ('close', rc, out, err))
            fresh = [i for i in issues() if i['number'] not in before]
            need(len(fresh) == 1 and fresh[0]['state'] == 'open', fresh)
            fid = issue_id(fresh[0])
            need(fid and int(fid[2:]) > top and fresh[0]['title'].startswith(fid + ': '), (fid, top))
            need(f'from: {did}' in fresh[0]['body'], fresh[0]['body'])
            need(f'refs/sdlc/ids/{fid}' in refs() and f'refs/sdlc/claims/{did}' not in refs(), refs())
            it = issue(n)
            need(it['state'] == 'closed' and fid in (outcome_of(it['body']) or ''), (it['state'], it['body']))
            fname = folder_with(C, fid)
            need(fname and f'{ISSUE_KEY}: {fresh[0]["number"]}\n' in handoff(C, fname).read_text(), fname)
            for args in (('roadmap',), ('check',)):
                rc, out, err = tk(D, *args)
                need(rc == 0, (args, rc, out, err))
        case('close-ticket', c_close_ticket, 'store')

        def c_check_stale_block():
            rc, out, err = tk(B, 'roadmap')
            need(rc == 0, (rc, out, err))

            def router():
                code = ('import sys; from pathlib import Path; sys.path.insert(0, sys.argv[1]); import tickets; '
                        "b = Path(sys.argv[2]); print(tickets.router_problems(b, tickets.ticket_set(b, b / 'tickets')))")
                p = subprocess.run([sys.executable, '-c', code, str(here), str(B)], cwd=str(B.parent), env=env,
                                   capture_output=True, text=True)
                need(p.returncode == 0, (p.returncode, p.stdout, p.stderr))
                return p.stdout
            got = router()
            need('router block stale' not in got, got)
            f = B / 'AGENTS.md'
            t = f.read_text()
            start, end = t.find('<!-- sdlc:managed:start'), t.find('<!-- sdlc:managed:end')
            need(0 <= start < t.find('# Work records') < end, 'no router block heading')
            f.write_text(t.replace('# Work records', '# Work papers', 1))
            rc, out, err = tk(B, 'check')
            need(rc == 0 and 'block stale' not in out + err, (rc, out, err))
            got = router()
            need('router block stale' in got, got)
        case('check-stale-block', c_check_stale_block, 'store')

        # migrate-issues: a file-store root M on its own fake remote (FAKE_GH_DIR mdata), so no id above titles an
        # issue there. T-0001 open, T-0002 claimed, T-0003 closed, T-0004 titles a closed ticket issue (#1) with no
        # issue: line, T-0005 has an issue: line already.
        mdata = tmp / 'gh-m'
        mdata.mkdir()
        menv = dict(env, FAKE_GH_DIR=str(mdata))
        M = new_root('m', store=False)

        def tm(*args):
            p = subprocess.run([sys.executable, str(here / 'tickets.py'), '--root', str(M), *args],
                               cwd=str(M.parent), env=menv, capture_output=True, text=True)
            return p.returncode, p.stdout, p.stderr

        def mcalls():
            p = mdata / 'calls.log'
            return [json.loads(ln) for ln in p.read_text().splitlines() if ln.strip()] if p.exists() else []

        def mwrites(rows):
            return [c for c in rows if '-X' in c and c[c.index('-X') + 1] in ('POST', 'PATCH', 'DELETE')]

        def mfolder(tid):
            return folder_with(M, tid)

        def mprep():
            for name in ('one', 'two', 'three', 'four', 'five'):
                rc, out, err = tm('new', 'feature', name, name.title() + ' ticket')
                need(rc == 0, (name, rc, out, err))
            rc, out, err = tm('claim', 'T-0002', '--by', 'em')
            need(rc == 0, ('claim', rc, out, err))
            rc, out, err = tm('close', mfolder('T-0003'), '--reason', 'selftest work finished here')
            need(rc == 0, ('close', rc, out, err))
            h = handoff(M, mfolder('T-0005'))
            h.write_text(with_issue(h.read_text(), 9))
            (mdata / 'issues.json').write_text(json.dumps([{
                'number': 1, 'title': 'T-0004: Four ticket', 'body': '', 'state': 'closed', 'state_reason': 'completed',
                'labels': [{'name': n} for n in (TICKET_LABEL, 'T-0004', 'status:done')],
                'html_url': 'https://github.com/o/r/issues/1'}]))

        def c_migrate_dry():
            mprep()
            before = {p: p.read_text() for p in sorted(M.rglob('*')) if p.is_file()}
            rc, out, err = tm('migrate-issues')
            need(rc == 0, (rc, out, err))
            need(out.strip().splitlines() == ['create T-0001 One ticket', 'create T-0002 Two ticket', 'skip T-0004 #1',
                                              'skip T-0005 #9', 'dry run: 2 to create; nothing written'], out)
            need(mcalls() and not mwrites(mcalls()), mcalls())
            need({p: p.read_text() for p in sorted(M.rglob('*')) if p.is_file()} == before, 'the dry run wrote a file')
        case('migrate-dry', c_migrate_dry, 'migration')

        def c_migrate_apply():
            rc, out, err = tm('migrate-issues', '--apply')
            need(rc == 0, (rc, out, err))
            got = out.strip().splitlines()
            need(got[:4] == ['create T-0001 One ticket', 'create T-0002 Two ticket', 'skip T-0004 #1', 'skip T-0005 #9']
                 and 'created T-0001 #2' in got and 'created T-0002 #3' in got and got[-1] == 'migrated 2 ticket(s)', got)
            rows = json.loads((mdata / 'issues.json').read_text())
            need([i['title'] for i in rows] == ['T-0004: Four ticket', 'T-0001: One ticket', 'T-0002: Two ticket'],
                 [i['title'] for i in rows])
            two = [lab['name'] for lab in rows[2]['labels']]
            need('status:claimed' in two and 'T-0002' in two and 'slug: two' in rows[2]['body'], (two, rows[2]['body']))
            rf = json.loads((mdata / 'refs.json').read_text())
            need(all(r in rf for r in ('refs/sdlc/ids/T-0001', 'refs/sdlc/ids/T-0002', 'refs/sdlc/claims/T-0002'))
                 and 'refs/sdlc/claims/T-0001' not in rf, rf)
            for tid, n in (('T-0001', 2), ('T-0002', 3), ('T-0004', 1), ('T-0005', 9)):
                need(f'{ISSUE_KEY}: {n}\n' in handoff(M, mfolder(tid)).read_text(), (tid, n))
            need(not any('T-0003' in i['title'] for i in rows), 'the closed ticket was imported')
            need('ticket_store: github' in (M / 'config').read_text(), (M / 'config').read_text())
        case('migrate-apply', c_migrate_apply, 'migration')

        def c_migrate_rerun():
            need('ticket_store: github' in (M / 'config').read_text(), 'root M is not in the github store')
            seen = len(mcalls())
            rc, out, err = tm('migrate-issues', '--apply')
            need(rc == 0 and out.strip().splitlines()[-1] == 'nothing to migrate', (rc, out, err))
            need(not any(c[c.index('-X') + 1] in ('POST', 'PATCH') for c in mcalls()[seen:] if '-X' in c),
                 mcalls()[seen:])
        case('migrate-rerun', c_migrate_rerun, 'migration')

        # T-1005: two github-store roots on a fresh remote each (gh-u, gh-h). The first root of a pair writes, the
        # second never had a folder for the closed ticket, so merged_set adds it as a closed entry there.
        def side(name, numbered):
            ddir = tmp / f'gh-{name}'
            ddir.mkdir()
            e = dict(env, FAKE_GH_DIR=str(ddir))
            roots = []
            for n in (name + '1', name + '2'):
                top = tmp / n
                top.mkdir()
                subprocess.run(['git', 'init', '-q', str(top)], check=True, env=e)
                r = top / '.sdlc'
                r.mkdir()
                (r / 'config').write_text('ticket_root: tickets\n' + ('ticket_folders: numbered\n' if numbered else '')
                                          + 'ticket_store: github\nticket_repo: o/r\n')
                roots.append(r)

            def run(r, *args):
                p = subprocess.run([sys.executable, str(here / 'tickets.py'), '--root', str(r), *args],
                                   cwd=str(r.parent), env=e, capture_output=True, text=True)
                return p.returncode, p.stdout, p.stderr

            def merged(r):
                code = ('import sys; from pathlib import Path; sys.path.insert(0, sys.argv[1]); import tickets; '
                        "b = Path(sys.argv[2]); print([(s, m.get('id'), m.get('status')) "
                        "for s, m in tickets.merged_set(b, b / 'tickets')[0]])")
                p = subprocess.run([sys.executable, '-c', code, str(here), str(r)], cwd=str(r.parent), env=e,
                                   capture_output=True, text=True)
                need(p.returncode == 0, (p.returncode, p.stdout, p.stderr))
                return p.stdout.strip()

            def rows():
                return json.loads((ddir / 'issues.json').read_text())
            return roots, run, merged, rows, ddir

        def ready(r, folder, depends=None, follow=None):
            h = handoff(r, folder)
            t = h.read_text().split('\n## Goal', 1)[0]
            t += ('\n## Goal\nGoal text.\n\n## Intent\n- Do: build it.\n- Non-goals: none.\n- Done when: it works.\n\n'
                  '## Context\nContext text.\n\n## Constraints\nNone\n')
            if follow:
                t += f'\n## Follow-ups\n- decide: {follow}\n'
            t = set_value(t, 'status', 'ready')
            h.write_text(set_value(t, 'depends', depends) if depends else t)

        def c_unnumbered():
            (U, V), tu, umerged, urows, _ = side('u', numbered=False)
            for name in ('ualpha', 'ubeta', 'ugamma'):
                rc, out, err = tu(U, 'new', 'feature', name, name.title() + ' ticket')
                need(rc == 0 and out.strip().splitlines()[-1].endswith(f'/tickets/{name}/handoff.md'), (rc, out, err))
            ready(U, 'ualpha')
            ready(U, 'ubeta', depends='[T-0001]')
            ready(U, 'ugamma', follow='Ualpha')  # the follow-up slug is ualpha, its title is not Ualpha ticket
            for tid in ('T-0001', 'T-0002', 'T-0003'):
                rc, out, err = tu(U, 'push', tid)
                need(rc == 0, ('push', tid, rc, out, err))
            rc, out, err = tu(U, 'close', 'ualpha', '--reason', 'selftest work finished here')
            need(rc == 0 and urows()[0]['state'] == 'closed', ('close', rc, out, err))
            got = umerged(V)
            need("('.ualpha', 'T-0001', 'done')" in got, got)
            for args in (('roadmap',), ('check',), ('claim', 'T-0002', '--by', 'vee')):
                rc, out, err = tu(V, *args)
                need(rc == 0, (args, rc, out, err))
            need('status: claimed' in handoff(V, 'ubeta').read_text(), 'root V has no claimed ubeta')
            text = (V / 'roadmap.md').read_text()
            need('Closed: 1 done, 0 dropped' in text and '| T-0001 | [' not in text
                 and '(https://github.com/o/r/issues/2)' in text, text)
            rc, out, err = tu(V, 'claim', 'T-0003', '--by', 'vee')
            need(rc == 0, ('claim', rc, out, err))
            before = len(urows())
            rc, out, err = tu(V, 'close', 'ugamma', '--reason', 'selftest work finished here')
            need(rc == 0 and 'duplicate of T-0001 (.ualpha)' in out + err, ('close', rc, out, err))
            need(len(urows()) == before, 'the follow-up filed a new ticket issue')
            for r in (U, V):
                rc, out, err = tu(r, 'check')
                need(rc == 0, ('check', r.parent.name, rc, out, err))
        case('unnumbered', c_unnumbered)

        def c_hand_closed():
            (H, K), th, hmerged, hrows, hdir = side('h', numbered=True)
            for name in ('hone', 'htwo'):
                rc, out, err = th(H, 'new', 'feature', name, name.title() + ' ticket')
                need(rc == 0, (name, rc, out, err))
            ready(H, '0001-hone')
            ready(H, '0002-htwo', depends='[T-0001]')
            for tid in ('T-0001', 'T-0002'):
                rc, out, err = th(H, 'push', tid)
                need(rc == 0, ('push', tid, rc, out, err))
            rc, out, err = th(K, 'roadmap')
            need(rc == 0 and 'Closed: 0 done, 0 dropped' in (K / 'roadmap.md').read_text(), (rc, out, err))
            rows = hrows()  # closed by hand on GitHub: the state changes, the status:ready label stays
            rows[0].update(state='closed', state_reason='completed')
            (hdir / 'issues.json').write_text(json.dumps(rows))
            need('status:ready' in label_names(hrows()[0]), label_names(hrows()[0]))
            got = hmerged(K)
            need("('.0001-hone', 'T-0001', 'done')" in got, got)
            for args in (('roadmap',), ('check',), ('claim', 'T-0002', '--by', 'kay')):
                rc, out, err = th(K, *args)
                need(rc == 0, (args, rc, out, err))
            text = (K / 'roadmap.md').read_text()
            need('Closed: 1 done, 0 dropped' in text and '| T-0001 | [' not in text, text)
        case('hand-closed', c_hand_closed)

        def c_plugin_cache():
            import plugin_min
            root = new_root('cache-check', store=False)
            installed = tmp / 'installed'
            manifest = installed / '9999' / plugin_min.MANIFEST['claude']
            manifest.parent.mkdir(parents=True)
            shutil.copyfile(here.parent / plugin_min.MANIFEST['claude'], manifest)
            parent = dict(env, SDLC_PLUGIN_CACHE=str(installed))

            def listing(environment):
                return subprocess.run([sys.executable, str(here / 'tickets.py'), '--root', str(root), 'list'],
                                      cwd=root.parent, env=environment, capture_output=True, text=True)

            direct = listing(parent)
            need(direct.returncode == 0 and '9999 installed' in direct.stderr, 'the planted install did not warn')
            isolated = listing(case_env(parent, tmp))
            need((isolated.returncode, isolated.stdout, isolated.stderr) == (0, direct.stdout, ''), isolated.stderr)
        case('plugin-cache', c_plugin_cache)

        def c_cloud_refuse():  # T-1013: the cloud proxy answers reads and refuses writes; push refuses in one line
            (C, _), tc, _, crows, cdir = side('cl', numbered=True)
            rc, out, err = tc(C, 'new', 'idea', 'cloud-seed', 'Cloud seed')  # before the cloud file: a real ticket
            need(rc == 0 and out.startswith('T-0001 #1 '), (rc, out, err))
            rows, rf = crows(), json.loads((cdir / 'refs.json').read_text())
            (cdir / 'cloud').write_text('')
            (cdir / 'calls.log').write_text('')
            rc, out, err = tc(C, 'push', 'T-0001')
            lines = err.strip().splitlines()
            need(rc == 1 and len(lines) == 1 and 'cloud proxy' in lines[0] and 'local session' in lines[0],
                 (rc, out, err))
            log = [json.loads(ln) for ln in (cdir / 'calls.log').read_text().splitlines() if ln.strip()]
            need(any('GET' in x for x in log) and any('PATCH' in x for x in log), log)
            # T-1048: new writes a ticket draft instead of refusing; the remote and the local id refs stay as they were
            rc, out, err = tc(C, 'new', 'idea', 'cloud-probe', 'Cloud thread probe')
            need(rc == 0 and (C / 'drafts' / 'cloud-probe.md').is_file() and 'commit and push' in err, (rc, out, err))
            need(crows() == rows and json.loads((cdir / 'refs.json').read_text()) == rf, 'the fake remote changed')
            need(sorted(x.name for x in (C / 'tickets').iterdir() if x.is_dir()) == ['0001-cloud-seed'],
                 'a local ticket folder was written')
            got = subprocess.run(['git', 'for-each-ref', '--format=%(refname)', 'refs/sdlc/ids'], cwd=str(C.parent),
                                 env=env, capture_output=True, text=True)
            need(got.returncode == 0 and got.stdout.split() == ['refs/sdlc/ids/T-0001'], ('local id ref left', got.stdout))
        case('cloud-refuse', c_cloud_refuse)

        # T-1178: close compares the issue with the local handoff and the text this checkout last published
        plan_mark = 'KEEP-REMOTE-REVISION'

        def plan_side(name, follow=None):
            """A claimed T-0001 on its own fake remote: (root, run, rows, gh dir, handoff path)."""
            (P, _), tp, _, prows, pdir = side(name, numbered=True)
            rc, out, err = tp(P, 'new', 'feature', name + 'one', name.title() + ' one')
            need(rc == 0, ('new', rc, out, err))
            folder = f'0001-{name}one'
            ready(P, folder, follow=follow)
            for args in (('push', 'T-0001'), ('claim', 'T-0001', '--by', 'bee')):
                rc, out, err = tp(P, *args)
                need(rc == 0, (args, rc, out, err))
            return P, tp, prows, pdir, handoff(P, folder)

        def edit_remote(prows, pdir):
            rows = prows()
            rows[0]['body'] += '\n## Implementation plan\n' + plan_mark + '\n'
            (pdir / 'issues.json').write_text(json.dumps(rows))

        def writes(pdir):
            log = [json.loads(ln) for ln in (pdir / 'calls.log').read_text().splitlines() if ln.strip()]
            return [c for c in log if '-X' in c and c[c.index('-X') + 1] != 'GET']

        def snapshot(P, pdir):
            files = {str(x): x.read_bytes() for x in sorted(P.parent.rglob('*'))
                     if x.is_file() and '.git' not in x.parts and x.name != 'close.lock'}  # the lock close holds
            got = subprocess.run(['git', 'for-each-ref', '--format=%(refname)'], cwd=str(P.parent), env=env,
                                 capture_output=True, text=True)
            return files, got.stdout, (pdir / 'issues.json').read_text(), (pdir / 'refs.json').read_text()

        def c_close_remote_plan():  # only the issue changed after claim: the newer plan is the one closed
            P, tp, prows, pdir, h = plan_side('rp')
            h.write_text(add_after(h.read_text(), 'id', 'branch: lane-rp'))  # local lane metadata, never compared
            edit_remote(prows, pdir)
            (pdir / 'calls.log').write_text('')
            rc, out, err = tp(P, 'close', h.parent.name, '--dry-run', '--reason', 'selftest work finished here')
            need(rc == 0 and 'adopt issue #1 text' in out and not writes(pdir), ('dry run', rc, out, err))
            rc, out, err = tp(P, 'close', h.parent.name, '--reason', 'selftest work finished here')
            need(rc == 0, ('close', rc, out, err))
            it = prows()[0]
            need(it['state'] == 'closed' and 'status:done' in label_names(it), (it['state'], label_names(it)))
            need(plan_mark in it['body'] and it['body'].count('\n## Outcome') == 1, it['body'])
            done = P / 'tickets' / ('.' + h.parent.name) / 'handoff.md'
            need(done.is_file() and plan_mark in done.read_text() and 'branch: lane-rp' in done.read_text(),
                 'the archived handoff lacks the remote plan or the lane line')
            need('refs/sdlc/claims/T-0001' not in json.loads((pdir / 'refs.json').read_text()), 'claim ref left')
        case('close-remote-plan', c_close_remote_plan)

        def c_close_plan_conflict():  # both copies changed: every mode refuses before any write; a merge closes once
            P, tp, prows, pdir, h = plan_side('pc', follow='Split the plan loader in two')
            local = h.read_text().replace('Context text.', 'Local context edit.', 1)
            h.write_text(local)
            edit_remote(prows, pdir)
            before = snapshot(P, pdir)
            (pdir / 'calls.log').write_text('')
            slug = h.parent.name
            for args in (('--reason', 'selftest work finished here'), ('--dry-run', '--reason', 'selftest'),
                         ('--preflight', '--reason', 'selftest'),
                         ('--reason', 'selftest', '--ticket', '1', '--expect', 'stale')):
                rc, out, err = tp(P, 'close', slug, *args)
                need(rc == 1 and 'both changed' in err and 'tickets.py push T-0001' in err, (args, rc, out, err))
            need(not writes(pdir), ('a write reached the remote', writes(pdir)))
            (pdir / 'calls.log').write_text('')
            need(snapshot(P, pdir) == before, 'the conflict refusal changed a local file, ref or the remote')
            it = prows()[0]
            need(it['state'] == 'open' and 'status:claimed' in label_names(it), (it['state'], label_names(it)))
            need(not (P / 'tickets' / ('.' + slug)).exists(), 'the folder was archived')
            h.write_text(local.rstrip('\n') + '\n\n## Implementation plan\n' + plan_mark + '\n')  # the reconciled copy
            for args in (('push', 'T-0001'), ('close', slug, '--reason', 'selftest work finished here')):
                rc, out, err = tp(P, *args)
                need(rc == 0, (args, rc, out, err))
            it = prows()[0]
            need(it['state'] == 'closed' and plan_mark in it['body'] and 'Local context edit.' in it['body']
                 and it['body'].count('\n## Outcome') == 1, (it['state'], it['body']))
            done = (P / 'tickets' / ('.' + slug) / 'handoff.md').read_text()
            need(plan_mark in done and 'Local context edit.' in done and done.count('\n## Outcome') == 1, done)
            need('refs/sdlc/claims/T-0001' not in json.loads((pdir / 'refs.json').read_text()), 'claim ref left')
        case('close-plan-conflict', c_close_plan_conflict)

        def c_close_local_edit():  # only the handoff changed: close publishes it; with no publish base it refuses
            P, tp, prows, pdir, h = plan_side('le')
            h.write_text(h.read_text().replace('Context text.', 'Local context edit.', 1))
            base = P / 'runtime' / 'issue-base' / 'T-0001.md'
            kept = base.read_text()
            base.unlink()
            rc, out, err = tp(P, 'close', h.parent.name, '--reason', 'selftest work finished here')
            need(rc == 1 and 'no record of the text it last published' in err, ('no base', rc, out, err))
            base.write_text(kept)
            rc, out, err = tp(P, 'close', h.parent.name, '--reason', 'selftest work finished here')
            need(rc == 0, ('close', rc, out, err))
            it = prows()[0]
            need(it['state'] == 'closed' and 'Local context edit.' in it['body'], (it['state'], it['body']))
            need(not base.exists(), 'the publish base outlived the close')
        case('close-local-edit', c_close_local_edit)

        def c_close_reservation_edit():  # T-1181: a parent edit or failed read during follow-up id reservation
            P, tp, prows, pdir, h = plan_side('rv', follow='Split the plan loader in two')
            slug, base = h.parent.name, P / 'runtime' / 'issue-base' / 'T-0001.md'
            other = 'refs/sdlc/ids/T-0002'  # held by another worker: close collides on it and moves on to T-0003
            held = json.loads((pdir / 'refs.json').read_text())
            held[other] = 'another-worker'
            (pdir / 'refs.json').write_text(json.dumps(held))

            def run_close(arm=None):
                rc, out, err = tp(P, 'close', slug, '--dry-run', '--reason', 'selftest work finished here')
                need(rc == 0 and out.strip().splitlines()[-1].startswith('expect '), ('dry run', rc, out, err))
                digest = out.strip().splitlines()[-1].split(' ', 1)[1]
                (pdir / 'calls.log').write_text('')
                if arm:
                    (pdir / 'arm.json').write_text(json.dumps(arm))
                try:
                    return tp(P, 'close', slug, '--reason', 'selftest work finished here', '--ticket', '1',
                              '--expect', digest)
                finally:
                    for f in ('arm.json', 'fail-issue-get'):
                        (pdir / f).unlink(missing_ok=True)

            def kept(rc, out, err, marks, why):
                need(rc == 1 and why in err, (rc, out, err))
                bad = [c for c in writes(pdir) if '/issues' in c[c.index('-X') + 2]]
                need(not bad, ('a parent PATCH or child issue POST ran', bad))
                rows, rmap = prows(), json.loads((pdir / 'refs.json').read_text())
                need(len(rows) == 1 and rows[0]['state'] == 'open' and 'status:claimed' in label_names(rows[0])
                     and all(k in rows[0]['body'] for k in marks) and '\n## Outcome' not in rows[0]['body'],
                     ('the parent changed', rows))
                need(rmap.get(other) == 'another-worker' and 'refs/sdlc/claims/T-0001' in rmap
                     and 'refs/sdlc/ids/T-0003' not in rmap, ('refs', rmap))
                got = subprocess.run(['git', 'for-each-ref', '--format=%(refname)', 'refs/sdlc/ids'],
                                     cwd=str(P.parent), env=env, capture_output=True, text=True).stdout.split()
                need(got == ['refs/sdlc/ids/T-0001'], ('local id refs', got))
                need(h.read_text() == local and base.read_text() == based, 'the local handoff or base changed')
                need(sorted(x.name for x in (P / 'tickets').iterdir()) == names,
                     ('an archive or a follow-up folder was written', list((P / 'tickets').iterdir())))
            local, based = h.read_text(), base.read_text()
            names = sorted(x.name for x in (P / 'tickets').iterdir())
            # control: an edit before reservation is the T-1178 refusal; nothing is reserved
            rc, out, err = run_close({'on': 'issue-get', 'nth': 2, 'do': 'edit',
                                      'text': '\n## Implementation plan\nEARLY-EDIT\n'})
            kept(rc, out, err, ['EARLY-EDIT'], 'changed while close ran')
            need(not [c for c in writes(pdir)], ('the early refusal wrote', writes(pdir)))
            rc, out, err = run_close({'on': 'ids-post', 'do': 'edit', 'text': 'RESERVATION-EDIT\n'})
            kept(rc, out, err, ['EARLY-EDIT', 'RESERVATION-EDIT'], 'changed while close reserved')
            need('rerun' in err and 'T-0003' in err, err)
            rc, out, err = run_close({'on': 'ids-post', 'do': 'fail'})
            kept(rc, out, err, ['EARLY-EDIT', 'RESERVATION-EDIT'], 'could not read issue #1 again')
            rc, out, err = run_close()  # a clean retry closes the newer plan once, with one follow-up
            need(rc == 0, ('retry', rc, out, err))
            rows = prows()
            need(len(rows) == 2 and issue_id(rows[1]) == 'T-0003' and rows[1]['state'] == 'open', rows)
            body = rows[0]['body']
            need(rows[0]['state'] == 'closed' and 'EARLY-EDIT' in body and 'RESERVATION-EDIT' in body
                 and body.count('\n## Outcome') == 1 and 'T-0003' in (outcome_of(body) or ''), body)
            done = (P / 'tickets' / ('.' + slug) / 'handoff.md').read_text()
            need('RESERVATION-EDIT' in done and done.count('\n## Outcome') == 1, done)
            rmap = json.loads((pdir / 'refs.json').read_text())
            need(rmap.get(other) == 'another-worker' and 'refs/sdlc/ids/T-0003' in rmap
                 and 'refs/sdlc/claims/T-0001' not in rmap, rmap)
        case('close-reservation-edit', c_close_reservation_edit)

        def peer_lane(name, hook=None):
            """T-1184: a claimed T-0001 with a follow-up, a peer worktree of the same repo, an optional
            reference-transaction hook, and the close digest: (root, run, rows, gh dir, handoff, peer, git, digest)."""
            P, tp, prows, pdir, h = plan_side(name, follow='Split the plan loader in two')
            peer = tmp / (name + '-peer')

            def g(*a):
                return subprocess.run(['git', *a], cwd=str(P.parent), env=env, capture_output=True, text=True)
            g('-c', 'user.name=Test', '-c', 'user.email=test@example.invalid', 'commit', '-qm', 'base', '--allow-empty')
            need(g('worktree', 'add', '--quiet', '--detach', str(peer), 'HEAD').returncode == 0, 'worktree add')
            if hook:
                hooks = tmp / (name + '-hooks')
                hooks.mkdir()
                f = hooks / 'reference-transaction'
                # sh starts it: macOS runs no script whose `#!` names another script, as in release-check-local.py
                f.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{f}.py" "$@"\n')
                (hooks / (f.name + '.py')).write_text(hook.replace('@DATA@', str(pdir)).replace('@PEER@', str(peer)))
                f.chmod(0o755)
                g('config', 'core.hooksPath', str(hooks))
            rc, out, err = tp(P, 'close', h.parent.name, '--dry-run', '--reason', 'selftest work finished here')
            need(rc == 0 and out.strip().splitlines()[-1].startswith('expect '), ('dry run', rc, out, err))
            (pdir / 'calls.log').write_text('')
            return P, tp, prows, pdir, h, peer, g, out.strip().splitlines()[-1].split(' ', 1)[1]

        def close_with(tp, P, h, digest, pdir, arm=None):
            if arm:
                (pdir / 'arm.json').write_text(json.dumps(arm))
            try:
                return tp(P, 'close', h.parent.name, '--reason', 'selftest work finished here', '--ticket', '1',
                          '--expect', digest)
            finally:
                (pdir / 'arm.json').unlink(missing_ok=True)

        def parent_kept(prows, pdir):
            bad = [c for c in writes(pdir) if '/issues' in c[c.index('-X') + 2]]
            need(not bad, ('a parent PATCH or child issue POST ran', bad))
            rows = prows()
            need(len(rows) == 1 and rows[0]['state'] == 'open' and 'status:claimed' in label_names(rows[0])
                 and '\n## Outcome' not in rows[0]['body'], ('the parent changed', rows))
            need('refs/sdlc/claims/T-0001' in json.loads((pdir / 'refs.json').read_text()), 'the claim ref went')

        def c_close_peer_reacquire():  # T-1184: a failed close never deletes a replacement another worktree made
            ref = 'refs/sdlc/ids/T-0002'
            # the issue's interleaving: the peer reacquires right after close's one local delete commits
            P, tp, prows, pdir, h, peer, g, digest = peer_lane('pa', PEER_HOOK)
            rc, out, err = close_with(tp, P, h, digest, pdir, {'on': 'ids-post', 'do': 'refuse'})
            need(rc == 1 and 'refused (HTTP 403)' in err and 'left open and claimed' in err, (rc, out, err))
            parent_kept(prows, pdir)
            events = (pdir / 'events').read_text().splitlines()
            blob = (pdir / 'reacquired').read_text()
            got = g('rev-parse', '--verify', '-q', ref).stdout.strip()
            need(len(events) == 1 and got == blob, ('deletions', events, 'peer wrote', blob, 'ref holds', got))
            # the ref swapped to the peer's object before close releases it: a delete by name would drop the peer's
            P, tp, prows, pdir, h, peer, g, digest = peer_lane('pb')
            rc, out, err = close_with(tp, P, h, digest, pdir, {'on': 'ids-post', 'do': 'refuse', 'peer': str(peer)})
            need(rc == 1 and 'refused (HTTP 403)' in err, (rc, out, err))
            parent_kept(prows, pdir)
            blob = json.loads((pdir / 'peer-blob').read_text())
            got = g('rev-parse', '--verify', '-q', ref).stdout.strip()
            need(got == blob, ('peer wrote', blob, 'ref holds', got or 'missing'))
        case('close-peer-reacquire', c_close_peer_reacquire)

        def c_close_release_fail():  # T-1184: a failed local release on a collision stops before the next id
            ref = 'refs/sdlc/ids/T-0002'
            P, tp, prows, pdir, h, peer, g, digest = peer_lane('rf', REFUSE_HOOK)
            held = json.loads((pdir / 'refs.json').read_text())
            held[ref] = 'another-worker'  # the next remote id is a peer's: close collides on it
            (pdir / 'refs.json').write_text(json.dumps(held))
            (pdir / 'refuse-delete').touch()
            rc, out, err = close_with(tp, P, h, digest, pdir)
            oid = g('rev-parse', '--verify', '-q', ref).stdout.strip()
            need(rc == 1 and oid and f'git update-ref -d {ref} {oid}' in err and f'git rev-parse {ref}' in err
                 and 'before reserving another id' in err and 'left open and claimed' in err, (rc, out, err))
            parent_kept(prows, pdir)
            rmap = json.loads((pdir / 'refs.json').read_text())
            need(rmap.get(ref) == 'another-worker' and 'refs/sdlc/ids/T-0003' not in rmap, ('remote refs', rmap))
            need(not [c for c in writes(pdir) if c[c.index('-X') + 1] == 'DELETE'], ('a remote delete ran',
                                                                                       writes(pdir)))
            got = g('for-each-ref', '--format=%(refname)', 'refs/sdlc/ids').stdout.split()
            need(got == ['refs/sdlc/ids/T-0001', ref], ('local id refs', got))
            need((pdir / 'events').read_text().splitlines() == ['refused'], 'the failed release was retried')
            # control: the printed recovery, then an ordinary retry makes one follow-up and one Outcome
            (pdir / 'refuse-delete').unlink()
            need(g('update-ref', '-d', ref, oid).returncode == 0, 'the printed recovery failed')
            rc, out, err = tp(P, 'close', h.parent.name, '--dry-run', '--reason', 'selftest work finished here')
            need(rc == 0, ('dry run', rc, out, err))
            digest = out.strip().splitlines()[-1].split(' ', 1)[1]
            rc, out, err = close_with(tp, P, h, digest, pdir)
            need(rc == 0, ('retry', rc, out, err))
            rows = prows()
            need(len(rows) == 2 and issue_id(rows[1]) == 'T-0003' and rows[0]['state'] == 'closed'
                 and rows[0]['body'].count('\n## Outcome') == 1, rows)
        case('close-release-fail', c_close_release_fail)

        def remote_refs(pdir):
            return json.loads((pdir / 'refs.json').read_text())

        def write_calls(pdir):
            return [(c[c.index('-X') + 1], c[c.index('-X') + 2]) for c in writes(pdir)]

        def refused_close(name, arm=None, deny=None, mark=None, peer_id=None):
            """T-1185: one refused close of a claimed parent with a follow-up. The parent, its plan, the local handoff
            and a peer's remote id must survive. Returns (stderr, gh dir, a function that retries to one follow-up)."""
            P, tp, prows, pdir, h, peer, g, digest = peer_lane(name)
            if peer_id:
                (pdir / 'refs.json').write_text(json.dumps(dict(remote_refs(pdir), **{peer_id: 'another-worker'})))
            local, body = h.read_text(), prows()[0]['body']
            if deny:
                (pdir / 'deny-delete.json').write_text(json.dumps(deny))
            if mark:
                (pdir / mark).touch()
            try:
                rc, out, err = close_with(tp, P, h, digest, pdir, arm)
            finally:
                for f in ('deny-delete.json', 'fail-head'):
                    (pdir / f).unlink(missing_ok=True)
            need(rc == 1 and 'left open and claimed' in err and 'rerun close' in err, (name, rc, out, err))
            parent_kept(prows, pdir)
            need(h.read_text() == local and prows()[0]['body'].startswith(body), (name, 'the handoff or plan changed'))
            need(not peer_id or remote_refs(pdir).get(peer_id) == 'another-worker', (name, remote_refs(pdir)))
            got = g('for-each-ref', '--format=%(refname)', 'refs/sdlc/ids').stdout.split()
            need(got == ['refs/sdlc/ids/T-0001'], (name, 'local id refs', got))

            def retry(want):
                rc, out, err = tp(P, 'close', h.parent.name, '--dry-run', '--reason', 'selftest work finished here')
                need(rc == 0, (name, 'dry run', rc, out, err))
                rc, out, err = close_with(tp, P, h, out.strip().splitlines()[-1].split(' ', 1)[1], pdir)
                need(rc == 0, (name, 'retry', rc, out, err))
                rows = prows()
                need(len(rows) == 2 and issue_id(rows[1]) == want and rows[0]['state'] == 'closed'
                     and rows[0]['body'].count('\n## Outcome') == 1, (name, rows))
                need(not peer_id or remote_refs(pdir).get(peer_id) == 'another-worker', (name, remote_refs(pdir)))
            return err, pdir, retry

        def c_close_remote_release():  # T-1185: only a confirmed DELETE or a confirmed absence reads as released
            ref, edit = 'refs/sdlc/ids/T-0002', {'on': 'ids-post', 'do': 'edit', 'text': 'RESERVATION-EDIT\n'}
            route = 'repos/o/r/git/' + ref
            for name, deny in (('da', None),  # the success control, then a ref already gone
                               ('db', {'text': 'gh: Reference does not exist (HTTP 422)', 'drop': True})):
                err, pdir, retry = refused_close(name, edit, deny)
                need('released T-0002;' in err and 'cleanup failed' not in err and 'unknown' not in err, (name, err))
                need(ref not in remote_refs(pdir) and write_calls(pdir).count(('DELETE', route)) == 1,
                     (name, remote_refs(pdir), write_calls(pdir)))
                retry('T-0002')
            for name, text in (('dc', 'gh: request refused (HTTP 403)'), ('dd', 'gh: request refused (HTTP 422)'),
                               ('de', 'gh: Not Found (HTTP 404)')):  # a rejected DELETE: the ref stays and is named
                err, pdir, retry = refused_close(name, edit, {'text': text})
                need('released' not in err and f'cleanup failed: T-0002: remote {ref} kept ({text})' in err
                     and f'gh api -X DELETE {route}' in err, (name, err))
                need(ref in remote_refs(pdir) and write_calls(pdir).count(('DELETE', route)) == 1,
                     (name, remote_refs(pdir), write_calls(pdir)))
                retry('T-0003')
            # a DELETE that met a 502 may have run, and a peer may hold the id since: unknown, with no delete command
            err, pdir, retry = refused_close('df', edit, {'text': 'gh: Bad Gateway (HTTP 502)'})
            need('released' not in err and 'cleanup failed' not in err and '-X DELETE' not in err
                 and 'remote outcome unknown: T-0002' in err and f'gh api repos/o/r/git/ref/{ref[5:]} ' in err, err)
            retry('T-0003')
        case('close-remote-release', c_close_remote_release)

        def c_close_lost_post():  # T-1185: a POST applied with its response lost is unknown: not deleted, not released
            peer_ref, ref = 'refs/sdlc/ids/T-0002', 'refs/sdlc/ids/T-0003'
            # T-0002 is a genuine peer collision, skipped and never deleted; the POST of T-0003 is the lost one
            err, pdir, retry = refused_close('la', {'on': 'ids-post', 'do': 'lost'}, peer_id=peer_ref)
            need('remote outcome unknown: T-0003' in err and ref in err and '(HTTP 502)' in err
                 and 'released' not in err and 'cleanup failed' not in err and '-X DELETE' not in err, err)
            need(f'gh api repos/o/r/git/ref/{ref[5:]} ' in err and 'does not show the owner' in err
                 and 'gh api "repos/o/r/issues?labels=T-0003&state=all"' in err, err)
            need(ref in remote_refs(pdir) and [m for m, _ in write_calls(pdir)] == ['POST', 'POST'],
                 (remote_refs(pdir), write_calls(pdir)))
            retry('T-0004')
            # controls: a refused POST, and a failed read before any POST, made no ref, so nothing is unknown
            for name, arm, mark in (('lb', {'on': 'ids-post', 'do': 'refuse'}, None), ('lc', None, 'fail-head')):
                err, pdir, retry = refused_close(name, arm, mark=mark)
                need('released T-0002;' in err and 'unknown' not in err, (name, err))
                need(peer_ref not in remote_refs(pdir) and 'DELETE' not in [m for m, _ in write_calls(pdir)],
                     (name, write_calls(pdir)))
                retry('T-0002')
            # new shares the reservation: the same unknown result, and a rerun takes the next id
            P, tp, prows, pdir, h, peer, g, digest = peer_lane('ld')
            (pdir / 'arm.json').write_text(json.dumps({'on': 'ids-post', 'do': 'lost'}))
            rc, out, err = tp(P, 'new', 'feature', 'ldtwo', 'Second one')
            need(rc == 1 and 'remote outcome unknown: T-0002' in err and 'cleanup failed' not in err
                 and [m for m, _ in write_calls(pdir)] == ['POST'] and peer_ref in remote_refs(pdir), (rc, out, err))
            rc, out, err = tp(P, 'new', 'feature', 'ldtwo', 'Second one')
            need(rc == 0 and out.startswith('T-0003 #2 '), (rc, out, err))
        case('close-lost-post', c_close_lost_post)

        # T-1230: a refused or lost request on the remote claim ref names the ref, the state left and the way out
        claim_ref = 'refs/sdlc/claims/T-0001'
        refusals = (('403', 'gh: request refused (HTTP 403)', False), ('404', 'gh: Not Found (HTTP 404)', False),
                    ('422', 'gh: request refused (HTTP 422)', False), ('502', 'gh: Bad Gateway (HTTP 502)', False),
                    ('502a', 'gh: Bad Gateway (HTTP 502)', True))  # 502a: applied, its response lost

        def denied(tp, P, pdir, text, drop, *args):
            (pdir / 'deny-delete.json').write_text(json.dumps({'kind': 'claims', 'text': text, 'drop': drop}))
            try:
                return tp(P, *args)
            finally:
                (pdir / 'deny-delete.json').unlink()

        def local_claim(P):
            return subprocess.run(['git', 'rev-parse', '--verify', '-q', claim_ref], cwd=str(P.parent), env=env,
                                  capture_output=True, text=True).stdout.strip()

        def names_ref(name, err, text, status):
            head = 'remote outcome unknown: ' if status.startswith('502') else f'remote {claim_ref} kept'
            need(head in err and claim_ref in err and text in err, (name, err))

        def c_release_claim_ref():
            P, tp, prows, pdir, h = plan_side('ca')
            for status, text, drop in refusals:
                if 'status: claimed' not in h.read_text():
                    rc, out, err = tp(P, 'claim', 'T-0001', '--by', 'bee')
                    need(rc == 0, (status, 'claim', rc, out, err))
                rc, out, err = denied(tp, P, pdir, text, drop, 'release', 'T-0001')
                need(rc == 1, (status, rc, out, err))
                names_ref(status, err, text, status)
                need('issue #1 reads status:ready' in err and 'local handoff is released' in err
                     and 'tickets.py release T-0001' in err
                     and ('if it names a claimed_by' in err) is status.startswith('502'), (status, err))
                need('status:ready' in label_names(prows()[0]) and 'status: ready' in h.read_text()
                     and not local_claim(P) and (claim_ref in remote_refs(pdir)) is not drop, (status, 'state'))
                again = h.read_text(), prows()
                rc, out, err = tp(P, 'release', 'T-0001')  # the rerun finishes the job
                need(rc == 0 and claim_ref in out and ('deleted' in out) is not drop, (status, 'rerun', rc, out, err))
                need(claim_ref not in remote_refs(pdir) and (h.read_text(), prows()) == again, (status, 'rerun state'))
            # a claim the issue names is a real claim, never a leftover ref: release undoes the issue's claim too
            held = json.loads(json.dumps(prows()))
            held[0]['labels'] = [{'name': 'status:claimed' if x['name'] == 'status:ready' else x['name']}
                                 for x in held[0]['labels']]
            held[0]['body'] = add_after(held[0]['body'], 'created', 'claimed_by: pat 2026-12-20')
            (pdir / 'issues.json').write_text(json.dumps(held))
            (pdir / 'refs.json').write_text(json.dumps(dict(remote_refs(pdir), **{claim_ref: 'peer'})))
            rc, out, err = tp(P, 'release', 'T-0001')
            need(rc == 0 and 'leftover' not in out and 'status:ready' in label_names(prows()[0])
                 and 'claimed_by:' not in prows()[0]['body'] and claim_ref not in remote_refs(pdir),
                 ('named', rc, out, err, prows()[0]))
        case('release-claim-ref', c_release_claim_ref)

        def c_close_claim_ref():
            for status, text, drop in refusals:
                P, tp, prows, pdir, h = plan_side('cb' + status, follow='Split the plan loader in two')
                slug, local = h.parent.name, h.read_text()
                rc, out, err = tp(P, 'close', slug, '--dry-run', '--reason', 'selftest work finished here')
                need(rc == 0, (status, 'dry run', rc, out, err))
                args = ('close', slug, '--reason', 'selftest work finished here', '--ticket', '1', '--expect',
                        out.strip().splitlines()[-1].split(' ', 1)[1])
                rc, out, err = denied(tp, P, pdir, text, drop, *args)
                need(rc == 0 and 'warning: ' in out, (status, rc, out, err))
                names_ref(status, out, text, status)
                need('issue #1 is closed (status:done)' in out and 'tickets.py release T-0001' in out, (status, out))
                rows, done = prows(), P / 'tickets' / ('.' + slug) / 'handoff.md'
                need(len(rows) == 2 and rows[0]['state'] == 'closed' and done.is_file() and not h.exists()
                     and folder_with(P, 'T-0002') and not local_claim(P), (status, 'state', rows))
                need(all(t.count('\n## Outcome') == 1 and 'T-0002' in outcome_of(t)
                         for t in (rows[0]['body'], done.read_text())), (status, 'the Outcome lost its follow-up'))
                need((claim_ref in remote_refs(pdir)) is not drop, (status, remote_refs(pdir)))
                kept = done.read_text()
                rc, out, err = tp(P, 'release', 'T-0001')  # the printed command finishes the job
                need(rc == 0 and claim_ref in out and claim_ref not in remote_refs(pdir), (status, rc, out, err))
                need(prows() == rows and done.read_text() == kept, (status, 'release changed a closed ticket'))
        case('close-claim-ref', c_close_claim_ref)

        def c_claim_post():
            P, tp, prows, pdir, h = plan_side('cc')
            need(tp(P, 'release', 'T-0001')[0] == 0, 'release')
            local, rows, claim = h.read_text(), prows(), ('claim', 'T-0001', '--by', 'bee')
            unrelated = 'gh: Object does not exist (HTTP 422)'

            def armed(arm, *args):
                (pdir / 'arm.json').write_text(json.dumps(arm))
                try:
                    return tp(P, *args)
                finally:
                    (pdir / 'arm.json').unlink(missing_ok=True)

            def untouched(what):
                need(h.read_text() == local and prows() == rows and not local_claim(P), (what, 'state changed'))
            # an unrelated 422 is a refusal, not another session's claim
            rc, out, err = armed({'on': 'claims-post', 'do': 'refuse', 'text': unrelated}, *claim)
            need(rc == 1 and 'already claimed' not in err and f'could not create remote {claim_ref} ({unrelated})' in err
                 and 'rerun claim' in err and claim_ref not in remote_refs(pdir), (rc, out, err))
            untouched('422')
            rc, out, err = armed({'on': 'ids-post', 'do': 'refuse', 'text': unrelated}, 'new', 'idea', 'zed', 'Zed')
            need(rc == 1 and unrelated in err and prows() == rows, ('new', rc, out, err))  # not a skipped id
            # a lost POST leaves the ref; it is named, never deleted, and the printed commands clear it
            (pdir / 'calls.log').write_text('')
            rc, out, err = armed({'on': 'claims-post', 'do': 'lost'}, *claim)
            need(rc == 1 and f'remote outcome unknown: the request to create remote {claim_ref}' in err
                 and 'tickets.py release T-0001' in err and claim_ref in remote_refs(pdir)
                 and [m for m, _ in write_calls(pdir)] == ['POST'], (rc, out, err, write_calls(pdir)))
            untouched('lost')
            rc, out, err = tp(P, *claim)
            need(rc == 1 and 'already claimed (remote' in err and 'tickets.py release T-0001' in err
                 and '--handover' not in err, (rc, out, err))
            rc, out, err = tp(P, 'release', 'T-0001')
            need(rc == 0 and claim_ref not in remote_refs(pdir), (rc, out, err))
            # a claim undone after its PATCH failed says when its own ref could not be deleted
            (pdir / 'fail-patch').touch()
            rc, out, err = denied(tp, P, pdir, 'gh: request refused (HTTP 403)', False, *claim)
            (pdir / 'fail-patch').unlink()
            need(rc == 1 and 'patch refused' in err and f'remote {claim_ref} kept (gh: request refused' in err
                 and 'tickets.py release T-0001' in err and claim_ref in remote_refs(pdir), (rc, out, err))
            untouched('patch')
            need(tp(P, 'release', 'T-0001')[0] == 0, 'release of the kept ref')
            rc, out, err = tp(P, *claim)
            need(rc == 0 and 'status:claimed' in label_names(prows()[0]), (rc, out, err))
            # a handover whose POST was lost: the same command again finishes it
            (pdir / 'refs.json').write_text(json.dumps({k: v for k, v in remote_refs(pdir).items() if k != claim_ref}))
            take = ('claim', 'T-0001', '--by', 'cee', '--handover', '--reason', 'selftest session ended')
            rc, out, err = armed({'on': 'claims-post', 'do': 'lost'}, *take)
            need(rc == 1 and 'rerun the same claim' in err and 'tickets.py release' not in err, (rc, out, err))
            rc, out, err = tp(P, *take)
            need(rc == 0 and 'claimed_by: cee ' in prows()[0]['body'], (rc, out, err))
        case('claim-post', c_claim_post)

        # T-1322: the label status:claimed on plain issues. Each case has its own fake remote.
        def plain(ddir, *rows):
            """Add issues to the fake remote: (number, title, labels, extra fields)."""
            f = ddir / 'issues.json'
            have = json.loads(f.read_text()) if f.exists() else []
            have += [dict({'number': n, 'title': title, 'body': f'Body {n}', 'state': 'open', 'state_reason': None,
                           'labels': [{'name': x} for x in labels]}, **extra) for n, title, labels, extra in rows]
            f.write_text(json.dumps(have))

        def by_number(rows):
            return {i['number']: i for i in rows()}

        def marked(rows):
            return [n for n, i in sorted(by_number(rows).items()) if 'status:claimed' in label_names(i)]

        def gh_log(ddir):
            f = ddir / 'calls.log'
            return f.read_text() if f.exists() else ''

        def sources(h, value):
            t = drop_keys(h.read_text(), ('source_issues',))
            h.write_text(add_after(t, 'created', f'source_issues: {value}') if value else t)

        def ok(res, *texts):
            rc, out, err = res
            need(rc == 0 and all(x in out for x in texts), (texts, res))
            return out

        def file_side(name, *lines):
            """A file-store root with one ready ticket T-0001 and lines in its config: (root, run, rows, gh dir, handoff)."""
            (R, _), run, _, rows, ddir = side(name, numbered=True)
            (R / 'config').write_text('ticket_root: tickets\nticket_folders: numbered\nticket_repo: o/r\n'
                                      + ''.join(x + '\n' for x in lines))
            ok(run(R, 'new', 'feature', 'one', 'One ticket'))
            ready(R, '0001-one')
            return R, run, rows, ddir, handoff(R, '0001-one')

        def c_source_check():
            R, run, rows, ddir, h = file_side('sa')
            for value, why in (('612', "source_issues '612' is not a list"), ('[612, abc]', "entry 'abc' is not an issue"),
                               ('[#612]', "entry '#612' is not"), ('[0]', "entry '0' is not"),
                               ('[612 613]', "entry '612 613' is not")):
                sources(h, value)
                rc, out, err = run(R, 'check')
                need(rc == 1 and err.startswith('0001-one: source_issues') and why in err, (value, rc, out, err))
            for value in ('[]', '[612, 613]  # plain issues', None):
                sources(h, value)
                ok(run(R, 'roadmap'))
                ok(run(R, 'check'))
        case('source-check', c_source_check)

        def c_source_claim():
            (R, Q), run, _, rows, ddir = side('sb', numbered=True)
            for name in ('one', 'two'):
                ok(run(R, 'new', 'feature', name, name.title() + ' ticket'))
            plain(ddir, (3, 'Plain three', ['bug'], {}), (4, 'Plain four', [], {}), (5, 'Plain five', [], {'state': 'closed'}),
                  (6, 'A pull request', [], {'pull_request': {'url': 'x'}}), (7, 'Not named', [], {}))
            ready(R, '0001-one')
            sources(handoff(R, '0001-one'), '[3, 4, 5, 6, 2]')
            ok(run(R, 'push', 'T-0001'))
            before = by_number(rows)
            out = ok(run(R, 'claim', 'T-0001', '--by', 'bee'), 'source issues marked status:claimed: #3, #4\n',
                     'warning: source issue #5 is closed', 'warning: source issue #6 is a pull request',
                     'warning: source issue #2 is itself ticket T-0002: use tickets.py claim T-0002')
            need(marked(rows) == [1, 3, 4] and 'still open' not in out, (marked(rows), out))
            after = by_number(rows)
            need(label_names(after[3]) == ['bug', 'status:claimed'] and all(
                after[n][k] == before[n][k] for n in (3, 4) for k in ('title', 'body', 'state')), after)
            need(all(after[n] == before[n] for n in (2, 5, 6, 7)), 'an issue that is not a plain open one changed')
            out = ok(run(R, 'release', 'T-0001'), 'source issues freed of status:claimed: #3, #4, #5')
            need(marked(rows) == [] and 'still open' not in out, (marked(rows), out))
            need({n: i for n, i in by_number(rows).items() if n != 1} == {n: i for n, i in before.items() if n != 1},
                 'a released issue is not as it was')
            ok(run(Q, 'claim', 'T-0001', '--by', 'cee'))  # a second checkout, which had no folder
            need(marked(rows) == [1, 3, 4], marked(rows))
            now = rows()
            next(i for i in now if i['number'] == 4)['state'] = 'closed'  # a merged PR closed it
            (ddir / 'issues.json').write_text(json.dumps(now))
            out = ok(run(Q, 'close', '0001-one', '--reason', 'selftest work finished here'))
            need(out.splitlines()[-4:-2] == ['source issues freed of status:claimed: #3, #4, #5',
                                             'source issues still open: #3'], out)
            need(marked(rows) == [] and by_number(rows)[3]['state'] == 'open', rows())
            # a leftover remote ref released in a checkout that has no folder of the ticket
            (ddir / 'arm.json').write_text(json.dumps({'on': 'claims-post', 'do': 'lost'}))
            need(run(Q, 'claim', 'T-0002', '--by', 'cee')[0] == 1, 'the lost claim passed')
            ok(run(Q, 'release', 'T-0002'), 'deleted the leftover remote')
        case('source-claim', c_source_claim)

        def c_source_files():
            for name, lines in (('sc', ()), ('sd', ('issue_labels: off',))):  # not allowed: gh is never called
                R, run, rows, ddir, h = file_side(name, *lines)
                sources(h, '[3]')
                ok(run(R, 'claim', 'T-0001', '--by', 'bee'))
                ok(run(R, 'release', 'T-0001'))
                ok(run(R, 'close', '0001-one', '--reason', 'selftest work finished here'))
                need(gh_log(ddir) == '', (name, gh_log(ddir)))
            R, run, rows, ddir, h = file_side('se', 'issue_labels: on  # plain issues')
            plain(ddir, (3, 'Plain three', ['bug'], {}))
            ok(run(R, 'claim', 'T-0001', '--by', 'bee'))
            ok(run(R, 'release', 'T-0001'))
            need(gh_log(ddir) == '', ('no source_issues', gh_log(ddir)))
            sources(h, '[3]')
            ok(run(R, 'claim', '0001-one', '--by', 'bee'), 'marked status:claimed: #3')  # by folder name
            need(marked(rows) == [3], rows())
            ok(run(R, 'release', 'T-0001'), 'freed of status:claimed: #3')
            need(marked(rows) == [], rows())
            ok(run(R, 'claim', 'T-0001', '--by', 'bee'))
            ok(run(R, 'close', '0001-one', '--reason', 'selftest work finished here'), 'source issues still open: #3')
            need(marked(rows) == [] and label_names(rows()[0]) == ['bug'] and rows()[0]['state'] == 'open', rows())
        case('source-files', c_source_files)

        def c_source_warn():
            def warned(res, n, state):
                rc, out, err = res
                got = [ln for ln in out.splitlines() if 'warning:' in ln]
                need(rc == 0 and len(got) == 1 and got[0].startswith(f'warning: source issue #{n}: ')
                     and got[0].endswith(f'run later: tickets.py mark {n} {state}'), res)
                return got[0]
            (R, _), run, _, rows, ddir = side('sf', numbered=True)
            ok(run(R, 'new', 'feature', 'one', 'One ticket'))
            plain(ddir, (2, 'Plain two', [], {}), (3, 'Plain three', [], {}), (4, 'Plain four', [], {}))
            ready(R, '0001-one')
            h = handoff(R, '0001-one')
            sources(h, '[3]')
            ok(run(R, 'push', 'T-0001'))
            (ddir / 'fail-labels').touch()
            line = warned(run(R, 'claim', 'T-0001', '--by', 'bee'), 3, 'claimed')
            need('label refused second line' in line and marked(rows) == [1], (line, rows()))
            (ddir / 'fail-labels').unlink()
            ok(run(R, 'mark', '3', 'claimed'))  # the printed command
            (ddir / 'fail-labels').touch()
            warned(run(R, 'release', 'T-0001'), 3, 'free')
            need('status: ready' in h.read_text() and marked(rows) == [3], rows())
            ok(run(R, 'claim', 'T-0001', '--by', 'bee'))
            res = run(R, 'close', '0001-one', '--reason', 'selftest work finished here')
            warned(res, 3, 'free')
            need('source issues still open: #3' in res[1] and 'freed' not in res[1] and marked(rows) == [3]
                 and by_number(rows)[1]['state'] == 'closed', (res, rows()))
            # the file store: no network, a cloud thread, a repository name gh cannot use
            for name, mark, extra in (('sg', 'fail', ()), ('sh', 'cloud', ()), ('si', None, ('ticket_repo: bad',))):
                R, run, rows, ddir, h = file_side(name, 'issue_labels: on', *extra)
                plain(ddir, (3, 'Plain three', [], {}))
                sources(h, '[3]')
                if mark:
                    (ddir / mark).touch()
                warned(run(R, 'claim', 'T-0001', '--by', 'bee'), 3, 'claimed')
                need('status: claimed' in h.read_text() and marked(rows) == [], (name, rows()))
            # a bad local line, which the issue does not have, never stops the close
            for name, value, left in (('sj', '[abc, 3]', []), ('sk', '34', [3])):
                (R, _), run, _, rows, ddir = side(name, numbered=True)
                ok(run(R, 'new', 'feature', 'one', 'One ticket'))
                plain(ddir, (3, 'Plain three', [], {}))
                ready(R, '0001-one')
                sources(handoff(R, '0001-one'), '[3]')
                ok(run(R, 'push', 'T-0001'))
                ok(run(R, 'claim', 'T-0001', '--by', 'bee'))
                sources(handoff(R, '0001-one'), value)
                ok(run(R, 'close', '0001-one', '--reason', 'selftest work finished here'))
                need(marked(rows) == left, (name, rows()))
        case('source-warn', c_source_warn)

        def c_source_shared():  # T-1330: two tickets name one issue
            keeps = 'source issues that keep status:claimed for another claimed ticket: '
            work = 'selftest work finished here'
            (R, Q), run, _, rows, ddir = side('ta', numbered=True)
            for i, (name, src) in enumerate((('one', '[13, 14, 15]'), ('two', '[13]'), ('three', '[13, 15]'), ('four', '[14]'), ('five', '[15]')), 1):
                ok(run(R, 'new', 'feature', name, name.title() + ' ticket'))
                ready(R, f'000{i}-{name}')
                sources(handoff(R, f'000{i}-{name}'), src)
                ok(run(R, 'push', f'T-000{i}'))
            plain(ddir, *((n, f'Plain {n}', [], {}) for n in (13, 14, 15)))
            h = handoff(R, '0003-three')  # an old claimed_by line on a ready ticket is no claim
            h.write_text(add_after(h.read_text(), 'created', 'claimed_by: old 2026-12-01'))
            ok(run(R, 'push', 'T-0003'))

            def four(old, new):  # by hand on GitHub: the label on a ticket nobody claimed
                now = rows()
                now[3]['labels'] = [{'name': new if x['name'] == old else x['name']} for x in now[3]['labels']]
                (ddir / 'issues.json').write_text(json.dumps(now))
            four('status:ready', 'status:claimed')
            out = ok(run(R, 'claim', 'T-0001', '--by', 'bee'), 'marked status:claimed: #13, #14, #15')
            ok(run(R, 'claim', 'T-0005', '--by', 'bee'))
            ok(run(Q, 'release', 'T-0005'))  # in a second clone: the local claim ref of the first stays
            took = ok(run(Q, 'claim', 'T-0002', '--by', 'cee'), 'marked status:claimed: #13')  # ready in the files of the first
            code = ('import sys; from pathlib import Path; sys.path.insert(0, sys.argv[1]); import tickets; '
                    "print(dict(tickets.claimed_sources(Path(sys.argv[2]), {'id': 'T-0001'})))")
            p = subprocess.run([sys.executable, '-c', code, str(here), str(R)], cwd=str(R.parent),
                               env=dict(env, FAKE_GH_DIR=str(ddir)), capture_output=True, text=True)
            need(p.stdout.strip() == "{13: ['T-0002']}", (p.stdout, p.stderr))  # not itself, though it is claimed
            need(keeps not in out + took and 'status: ready' in handoff(R, '0002-two').read_text(), out)
            seen = len(gh_log(ddir))
            out = ok(run(R, 'release', 'T-0001'), 'freed of status:claimed: #14, #15\n', keeps + '#13 (T-0002)')
            need('state=all' not in gh_log(ddir)[seen:].partition('/issues/13')[2], 'every ticket is read again for each issue')
            need([n for n in marked(rows) if n > 5] == [13] and 'warning: source' not in out, (marked(rows), out))
            four('status:claimed', 'status:ready')
            ok(run(R, 'claim', 'T-0001', '--by', 'bee'))
            out = ok(run(Q, 'close', '0002-two', '--reason', work), keeps + '#13 (T-0001)', 'source issues still open: #13')
            need([n for n in marked(rows) if n > 5] == [13, 14, 15] and 'freed' not in out, (marked(rows), out))
            out = ok(run(R, 'close', '0001-one', '--reason', work), 'freed of status:claimed: #13, #14, #15')  # the last
            need([n for n in marked(rows) if n > 5] == [] and keeps not in out, (marked(rows), out))
            # the file store, with a claim made in another worktree: only its shared ref shows it here
            R, run, rows, ddir, h = file_side('tb', 'issue_labels: on')
            ok(run(R, 'new', 'feature', 'two', 'Two ticket'))
            ready(R, '0002-two')
            plain(ddir, (3, 'Plain three', [], {}))
            for x in (h, handoff(R, '0002-two')):
                sources(x, '[3]')
            for a in (('add', '-A'), ('commit', '-qm', 'tickets'), ('worktree', 'add', '-q', '--detach', str(tmp / 'tb-wt'))):
                subprocess.run(['git', '-C', str(R.parent), '-c', 'user.name=x', '-c', 'user.email=x@x', *a], check=True, env=env)
            W = tmp / 'tb-wt' / R.name
            ok(run(R, 'claim', 'T-0001', '--by', 'bee'))
            ok(run(W, 'claim', 'T-0002', '--by', 'cee'))
            (ddir / 'fail').touch()  # GitHub is down: never the advice to free it
            out = ok(run(R, 'release', 'T-0001'), 'warning: source issue #3: ', 'status:claimed stays for T-0002')
            need('run later' not in out, out)
            (ddir / 'fail').unlink()
            ok(run(R, 'claim', 'T-0001', '--by', 'bee'))
            ok(run(R, 'close', '0001-one', '--reason', work), keeps + '#3 (T-0002)')
            need(marked(rows) == [3], rows())
            ok(run(W, 'release', 'T-0002'), 'freed of status:claimed: #3')
            need(marked(rows) == [], rows())
        case('source-shared', c_source_shared)

        def c_label_look():
            look = {'name': 'status:claimed', 'color': 'fbca04', 'description': 'Being worked on now'}

            def label(ddir):
                return json.loads((ddir / 'labels.json').read_text()).get('status:claimed')
            for name, own in (('la1', None), ('la2', dict(look, color='123456', description='Ours'))):
                (R, _), run, _, rows, ddir = side(name, numbered=True)
                if own:
                    (ddir / 'labels.json').write_text(json.dumps({'status:claimed': own}))
                ok(run(R, 'new', 'feature', 'one', 'One ticket'))
                need(label(ddir) == own, 'new made the label')
                ready(R, '0001-one')
                ok(run(R, 'push', 'T-0001'))
                ok(run(R, 'claim', 'T-0001', '--by', 'bee'))  # the ticket's own issue
                need(label(ddir) == (own or look), (name, label(ddir)))
            R, run, rows, ddir, h = file_side('la3', 'issue_labels: on')
            plain(ddir, (3, 'Plain three', [], {}))
            ok(run(R, 'mark', '3', 'claimed'))
            need(label(ddir) == look, label(ddir))
            R, run, rows, ddir, h = file_side('la4')
            ok(run(R, 'claim', 'T-0001', '--by', 'bee'))
            ok(run(R, 'migrate-issues', '--apply'))  # creates an issue that is claimed already
            need(marked(rows) == [1] and label(ddir) == look, (rows(), label(ddir)))
        case('label-look', c_label_look)

        def c_mark():
            for name, lines in (('ma', ()), ('mb', ('issue_labels: off',))):
                R, run, rows, ddir, h = file_side(name, *lines)
                rc, out, err = run(R, 'mark', '3', 'claimed')
                need(rc == 1 and '`issue_labels: on`' in err and gh_log(ddir) == '', (name, rc, out, err))
            R, run, rows, ddir, h = file_side('mc', 'issue_labels: on')
            plain(ddir, (3, 'Plain three', ['bug'], {}), (4, 'Closed', ['status:claimed'], {'state': 'closed'}),
                  (5, 'A pull request', [], {'pull_request': {'url': 'x'}}), (6, 'T-0006: By label', ['ticket'], {}),
                  (7, 'T-0007: By id label', ['T-0007'], {}), (8, 'T-0008: Only a title', [], {}),
                  (9, 'A support ticket', ['ticket'], {}))
            start = by_number(rows)
            for bad in ('abc', '0', '3/labels'):
                rc, out, err = run(R, 'mark', bad, 'claimed')
                need(rc == 1 and 'is not an issue number' in err and gh_log(ddir) == '', (bad, rc, out, err))
            for n, why in ((4, 'is closed'), (5, 'is a pull request'), (6, 'tickets.py claim T-0006'),
                           (7, 'tickets.py claim T-0007')):
                for state in ('claimed', 'free'):
                    rc, out, err = run(R, 'mark', str(n), state)
                    need(rc == 1 and why in err, (n, state, rc, out, err))
            need(by_number(rows) == start, 'a refused mark changed an issue')
            need(run(R, 'mark', '3', 'done')[0] == 2, 'an unknown state passed')
            for n in (3, 8, 9):
                ok(run(R, 'mark', str(n), 'claimed'), f'issue #{n}: status:claimed set')
            need(marked(rows) == [3, 4, 8, 9] and label_names(by_number(rows)[3]) == ['bug', 'status:claimed'], rows())
            seen = len(write_calls(ddir))
            ok(run(R, 'mark', '3', 'claimed'), 'issue #3 is already marked')
            need(len(write_calls(ddir)) == seen, 'marking a marked issue wrote')
            ok(run(R, 'mark', '3', 'free'), 'issue #3: status:claimed removed')
            need(by_number(rows)[3] == start[3], rows())
            ok(run(R, 'mark', '3', 'free'), 'issue #3 is not marked')
            (G, _), run, _, rows, ddir = side('md', numbered=True)  # the github store needs no line
            plain(ddir, (3, 'Plain three', [], {}))
            (G / 'tickets').mkdir()
            ok(run(G, 'mark', '3', 'claimed'), 'status:claimed set')
        case('mark', c_mark)

        def c_issues_claimed():
            (R, _), run, _, rows, ddir = side('ia', numbered=True)
            for name in ('one', 'two', 'three', 'four'):
                ok(run(R, 'new', 'feature', name, name.title() + ' ticket'))
            ok(run(R, 'issues', '--claimed'))
            c = ['status:claimed']
            plain(ddir, (16, 'Closed', c, {'state': 'closed'}), (15, 'A pull request', c, {'pull_request': {'url': 'x'}}),
                  (14, 'Forgotten  ' + 'x' * 130, c, {}), (13, 'Of three', c, {}), (12, 'Of two', c, {}),
                  (11, 'Of one', [], {}), (10, 'Not marked', [], {}))
            for i, (name, src) in enumerate((('one', '[11]'), ('two', '[12]'), ('three', '[13]'), ('four', None)), 1):
                ready(R, f'000{i}-{name}')
                sources(handoff(R, f'000{i}-{name}'), src)
            h = handoff(R, '0003-three')  # an old claimed_by line on a ready ticket is no claim
            h.write_text(add_after(h.read_text(), 'created', 'claimed_by: old 2026-12-01'))
            for i in range(1, 5):
                ok(run(R, 'push', f'T-000{i}'))
            ok(run(R, 'claim', 'T-0001', '--by', 'bee'))
            now = rows()  # by hand on GitHub: the label on a ticket nobody claimed
            now[3]['labels'] = [{'name': 'status:claimed' if x['name'] == 'status:ready' else x['name']}
                                for x in now[3]['labels']]
            (ddir / 'issues.json').write_text(json.dumps(now))

            def ev(kind, name, day):
                return {'event': kind, 'label': {'name': name}, 'created_at': f'2026-11-{day:02d}T00:00:00Z'}
            events = json.loads((ddir / 'events.json').read_text())
            events['12'] = [ev('labeled', 'status:claimed', 1), ev('unlabeled', 'status:claimed', 2)] + [
                {'event': 'mentioned', 'created_at': '2026-11-03T00:00:00Z'}] * 99 + [
                ev('labeled', 'status:claimed', 4), ev('labeled', 'bug', 5), ev('unlabeled', 'status:claimed', 6)]
            events['13'] = [ev('labeled', 'status:claimed', 7)]
            events['4'] = [ev('labeled', 'status:claimed', 8)]
            (ddir / 'events.json').write_text(json.dumps(events))
            state = rows(), len(write_calls(ddir))
            out = ok(run(R, 'issues', '--claimed'))
            need(out.splitlines() == ['#4 2026-11-08T00:00:00Z T-0004 claimed T-0004: Four ticket',
                                      '#12 2026-11-04T00:00:00Z T-0002 ready Of two',
                                      '#13 2026-11-07T00:00:00Z T-0003 ready Of three',
                                      '#14 unknown no ticket ' + ('Forgotten ' + 'x' * 130)[:120]], out)
            need((rows(), len(write_calls(ddir))) == state, 'issues --claimed wrote')
            need(run(R, 'issues')[0] == 2, 'issues without --claimed passed')
            R, run, rows, ddir, h = file_side('ib', 'issue_labels: on')
            plain(ddir, (3, 'Plain three', [], {}))
            need(ok(run(R, 'issues', '--claimed')).strip() == 'none', 'not none')
            sources(h, '[3]')
            ok(run(R, 'claim', 'T-0001', '--by', 'bee'))
            need(ok(run(R, 'issues', '--claimed')).strip() == 'none', 'a claimed ticket names #3')
        case('issues-claimed', c_issues_claimed)

        def c_hidden_mutant():
            # A hidden removal passes its own case. Even another failure must not give it credit.
            passed = 'case new ok\ncase claim-race ok\n'
            for rc, err in [(0, ''), (1, 'FAIL: case list: unrelated\n')]:
                why, line = mutant_result('claim-race', subprocess.CompletedProcess([], rc, passed, err))
                need(why and not line, 'a hidden claim-race removal counted as red')
        case('hidden-mutant', c_hidden_mutant)
    return fails


PROPOSAL_EVAL = ('---\nrole: builder\nlevel: L2\nmodel: opus\neffort: low\nhost: claude\ntask_set: s\n'
                 'pass_rate: 1/1\ncost_usd: unknown\ndate: 2026-10-01\nevidence: https://example.com/e\n---\n'
                 '## Method\n\nm\n\n## Result\n\nr\n')


def mutant_copy(here, dest, name, old, new):
    """A copy of the plugin at dest (scripts copied, every other entry linked) with old replaced by new in name, or
    the reason it cannot be made."""
    src = (here / name).read_text(encoding='utf-8')
    if src.count(old) != 1:
        return f'mutant site found {src.count(old)} times in {name}, want 1'
    plugin = dest / 'plugin'
    shutil.copytree(str(here), str(plugin / 'scripts'), ignore=shutil.ignore_patterns('__pycache__'))
    for p in here.parent.iterdir():
        if p.name != 'scripts':
            os.symlink(str(p), str(plugin / p.name))
    (plugin / 'scripts' / name).write_text(src.replace(old, new, 1), encoding='utf-8')
    return None


def run_mutant(here, mutant, cases):
    """Run one mutant in its own temporary copy; return (failure line or None, 'red' line or None)."""
    label, name, old, new = mutant
    with tempfile.TemporaryDirectory() as td:
        why = mutant_copy(here, Path(td), name, old, new)
        if why:
            return f'mutant {label}: {why}', None
        r = subprocess.run([sys.executable, str(Path(td) / 'plugin' / 'scripts' / 'ticket_issues.py'),
                            'selftest', '--no-mutants', '--case', ','.join(cases)],
                           capture_output=True, text=True)
    return mutant_result(label, r)


def mutant_result(label, r):
    red = [ln for ln in r.stdout.splitlines() + r.stderr.splitlines() if ln.startswith('FAIL: case ')]
    if r.returncode != 1 or not red:
        return f'mutant {label}: no failing case (exit {r.returncode})', None
    if label == 'gh-issue':
        if not any(ln.startswith('FAIL: case new:') and 'GraphQL is not allowed' in ln for ln in red):
            return f'mutant {label}: new did not catch the forbidden gh command: {red[:3]}', None
    elif not (any(ln.startswith(f'FAIL: case {label}:') for ln in red) and 'case new ok' in r.stdout.splitlines()):
        return f'mutant {label}: red, but not on case {label} alone: {red[:3]}', None
    return None, f'mutant {label} red'


def parts(here, spec, only, mutants):
    """Keep ordinary groups whole. Replay a mutant through its target on a fresh copy of that group's fixture."""
    import shards
    catalog = []
    run_cases(here, None, catalog=catalog)
    groups = {}
    # Build prefixes before filtering: --case can select a mutant whose setup is outside the selection.
    prefixes = {}
    replay = {'gh-issue': ['new']}
    for name, group in catalog:
        prior = prefixes.setdefault(group, [])
        if name != 'new':
            prior.append(name)
        replay[name] = ['new', *prior]
        if only is None or name in only:
            groups.setdefault(group, []).append(name)
    rows = [m for m in mutants if only is None or m[0] in only]
    weights = [len(names) for names in groups.values()]
    weights += [len(replay[m[0]]) for m in rows]
    i, n = shards.parse_spec(spec) if spec else (1, 1)
    picked = shards.pack(weights, n)
    names = [name for k, group in enumerate(groups.values()) if picked[k] == i - 1 for name in group]
    # Several independent mutations have the same target case. Keep their identities distinct.
    selected = [(f'mutant-{k + 1}-{row[0]}', row, replay[row[0]]) for k, row in enumerate(rows)
                if picked[len(groups) + k] == i - 1]
    return names, selected


def selftest(argv):
    here = Path(__file__).resolve().parent
    args = list(argv)
    only = None
    if '--case' in args:
        pos = args.index('--case')
        if pos + 1 == len(args):
            print('ticket_issues.py: --case needs names', file=sys.stderr)
            return 2
        only = args[pos + 1].split(',')
        del args[pos:pos + 2]
    mutants = MUTANTS + LABEL_MUTANTS
    if '--no-mutants' in args:
        args.remove('--no-mutants')
        mutants = []
    import shards
    try:
        spec, listing = shards.selftest_args(args)
    except ValueError as exc:
        print(f'ticket_issues.py: {exc}', file=sys.stderr)
        return 2
    only, selected = parts(here, spec, only, mutants)
    if listing:
        for name in only + [label for label, _, _ in selected]:
            print(f'case {name}')
        return 0
    fails = run_cases(here, print, only) if only != [] else []
    if selected:
        # Bound nested parallelism when the check pool already runs several parts together.
        workers = max(1, min(2 if spec else 8, os.cpu_count() or 1))
        with ThreadPoolExecutor(max_workers=workers) as pool:
            for why, line in pool.map(lambda item: run_mutant(here, *item[1:]), selected):
                if why:
                    fails.append(why)
                else:
                    print(line)
    for f in fails:
        print(f'FAIL: {f}', file=sys.stderr)
    print('ticket_issues selftest: ' + ('ok' if not fails else f'{len(fails)} failed'))
    return 1 if fails else 0


def main(argv):
    if argv[:1] == ['selftest']:
        return selftest(argv[1:])
    print('usage: ticket_issues.py selftest [--list] [--shard i/n] [--no-mutants] [--case NAME[,NAME...]]', file=sys.stderr)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
