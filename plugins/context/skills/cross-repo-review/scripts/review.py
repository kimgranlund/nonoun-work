#!/usr/bin/env python3
"""Check a review that compares several repositories. Reads the repositories, never changes them.

Usage:
  review.py pin REVIEW_DIR              write the commit of each repository that has none into review.json
  review.py check REVIEW_DIR [CAPTURE]  check the captures and findings.json, or one capture alone
  review.py table REVIEW_DIR            write table.md from the captures, when they pass
  review.py names REVIEW_DIR FILE...    fail when a text for the public names something private

Exit 0: passed. 1: problems, each on its own line. 2: the review cannot be read. The form of every file is in
references/format.md. Standard library only, Python 3.9 or later; git must be installed.
"""
import argparse
import json
import os
import posixpath
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

MAX_FILE = 2_000_000
MAX_REGEX = 800  # At most 400 nested groups, below the recursion limit even in Python 3.9.
NEAR = 3
ANSWERS = ('found', 'absent', 'unclear')
SHOWS = ('practice', 'rule', 'check', 'history')
VERDICTS = ('deliberate', 'harmless', 'harmful', 'contradictory')
ADVICE = ('keep', 'default', 'change')
HOME_PATH = re.compile(r'(?:/Users|/home|/Volumes)/[\w.-]+|/root/|[a-z]:[\\/]+Users[\\/]+[^\\/\s]+', re.I)
HOSTS = {'github.com', 'gitlab.com', 'bitbucket.org', 'codeberg.org'}
PROBES = ('', 'q', '7', '_', 'q z', '7 7', '- -')


class Unreadable(Exception):
    pass


def plain(text):
    """One form for letters with accents, which a Mac may store in two parts."""
    return unicodedata.normalize('NFC', text)


def load(path):
    try:
        return json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError) as error:
        raise Unreadable(f'{path}: {error}')


# A variable such as GIT_DIR, set inside a hook, would send git to another repository. Replaced objects are not what was
# pinned, and a clone that lacks objects must not fetch them.
ENV = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
ENV.update(GIT_NO_REPLACE_OBJECTS='1', GIT_OPTIONAL_LOCKS='0', GIT_TERMINAL_PROMPT='0')
# Git 2.34 ignores GIT_NO_LAZY_FETCH. Deny every transport, including local files.
ENV.update(GIT_NO_LAZY_FETCH='1', GIT_ALLOW_PROTOCOL='')


def git(repo, *args, data=None):
    """The output of a git command that only reads, or None when it fails."""
    done = subprocess.run(['git', '-C', str(repo), *args], input=data, capture_output=True, env=ENV)
    return done.stdout if done.returncode == 0 else None


class Repo:
    """One repository at one commit."""

    def __init__(self, entry):
        self.name, self.path, self.commit = entry['name'], entry['path'], entry.get('commit') or ''
        self.private = entry['visibility'] == 'private'
        self._files, self._texts = None, {}

    def place_problem(self):
        """Git climbs to the folder above when the path is no repository, and would then read the wrong one."""
        inside = git(self.path, 'rev-parse', '--show-toplevel') or git(self.path, 'rev-parse', '--absolute-git-dir')
        if inside is None:
            return f'{self.name}: {self.path} is no git repository'
        top = os.path.realpath(inside.decode().rstrip('\n'))
        # A folder of worktrees around a bare repository has a .git file and no files of its own.
        around_bare = (git(self.path, 'rev-parse', '--is-bare-repository') or b'').strip() == b'true' and (Path(self.path) / '.git').exists()
        return None if around_bare or os.path.samefile(top, self.path) else f'{self.name}: {self.path} is a folder inside {top}, not a repository'

    def problem(self):
        if self.place_problem():
            return self.place_problem()
        if not re.fullmatch(r'[0-9a-f]{40}|[0-9a-f]{64}', self.commit):
            return f'{self.name}: no full commit is pinned, run pin'
        if git(self.path, 'cat-file', '-e', self.commit + '^{commit}') is None:
            return f'{self.name}: commit {self.commit[:12]} is not in {self.path}'
        return None

    def commit_id(self, short):
        """The full id of the commit that starts with these characters. Git also takes the name of a tag or a branch here."""
        full = (git(self.path, 'rev-parse', '--verify', '--quiet', '--end-of-options', short + '^{commit}') or b'').decode().strip()
        return full if full.startswith(short) else None

    def files(self):
        """Path to blob id. A symbolic link or a submodule has None: its name counts, its text is not read."""
        if self._files is None:
            listing = git(self.path, 'ls-tree', '-r', '-z', '--full-tree', self.commit)
            if listing is None:
                raise Unreadable(f'{self.name}: cannot read the file list at {self.commit[:12]}. Check the commit or use a complete clone.')
            self._files = {}
            for row in listing.split(b'\0'):
                if row:
                    meta, name = row.split(b'\t', 1)
                    mode, kind, blob = meta.split()
                    self._files[name.decode('utf-8', 'backslashreplace')] = blob.decode() if kind == b'blob' and mode != b'120000' else None
        return self._files

    def texts(self, paths):
        """Path to text. None stands for a link, a submodule, or a file that is too large or not in UTF-8."""
        self._texts.update({p: None for p in paths if self.files()[p] is None})
        missing = [p for p in paths if p not in self._texts]
        out = git(self.path, 'cat-file', '--batch', data=''.join(self.files()[p] + '\n' for p in missing).encode()) or b''
        at = 0
        for p in missing:
            end = out.find(b'\n', at)
            head = out[at:end].split() if end >= 0 else []
            if len(head) != 3:
                raise Unreadable(f'{self.name}: the content of {p} is not in this clone. Fetch it yourself, this script never does.')
            size = int(head[2])
            raw, at = out[end + 1:end + 1 + size], end + size + 2
            try:
                text = None if b'\0' in raw or size > MAX_FILE else raw.decode('utf-8-sig')
            except UnicodeDecodeError:
                text = None
            self._texts[p] = text and plain(text).replace('\r\n', '\n').replace('\r', '\n')
        return {p: self._texts[p] for p in paths}

    def under(self, scope):
        """The files in the named files and folders, or all."""
        wanted = [posixpath.normpath(s.strip('/') or '.') for s in scope]
        return [p for p in self.files() if not wanted or '.' in wanted or any(p == w or p.startswith(w + '/') for w in wanted)]

    def search(self, pattern, scope, names=False):
        """First hit as path:line or None, and the files that were not searched. With names, only the paths are searched."""
        if names:
            return next((p for p in self.under(scope) if pattern.search(plain(p))), None), []
        skipped = []
        for path, text in self.texts(self.under(scope)).items():
            if text is None:
                skipped.append(path)
                continue
            hit = pattern.search(text)
            if hit:
                return f'{path}:{text.count(chr(10), 0, hit.start()) + 1}', skipped
        return None, skipped


def shape(value, fields, where, out):
    """fields: name -> (type, required, allowed values). True when the value can be read further."""
    if not isinstance(value, dict):
        out.append(f'{where}: must be an object')
        return False
    before = len(out)
    out.extend(f'{where}: unknown "{k}"' for k in value if k not in fields)
    for name, (kind, required, allowed) in fields.items():
        if name not in value:
            if required:
                out.append(f'{where}: "{name}" is missing')
        elif type(value[name]) is not kind:
            out.append(f'{where}: "{name}" must be {kind.__name__}')
        elif required and kind is str and not value[name].strip():
            out.append(f'{where}: "{name}" is empty')
        elif allowed and value[name] not in allowed:
            out.append(f'{where}: "{name}" must be one of {", ".join(allowed)}')
    return len(out) == before


QUOTE = {'ref': (str, True, None), 'quote': (str, True, None)}
CITED = dict(QUOTE, repo=(str, True, None))
SEARCH = {'pattern': (str, True, None), 'paths': (list, True, None), 'control': (str, True, None), 'in': (str, False, ('text', 'names'))}
RECORD = {'question': (str, True, None), 'answer': (str, True, ANSWERS), 'label': (str, True, None),
          'claim': (str, True, None), 'shows': (str, False, SHOWS), 'evidence': (list, False, None),
          'searches': (list, False, None), 'needs': (str, False, None)}
FINDING = {'id': (str, True, None), 'questions': (list, True, None), 'difference': (str, True, None),
           'verdict': (str, True, VERDICTS), 'reason': (str, True, None), 'evidence': (list, True, None),
           'advice': (str, True, ADVICE), 'cost': (str, False, None), 'reopens': (str, False, None),
           'reread_by': (str, False, None)}
REVIEW = {'schema_version': (int, True, (1,)), 'decision': (str, True, None), 'packs': (list, True, None),
          'repos': (list, True, None), 'private_terms': (list, False, None)}
REPO = {'name': (str, True, None), 'path': (str, True, None), 'visibility': (str, True, ('public', 'private')),
        'commit': (str, False, None), 'ref': (str, False, None)}


def quote_problem(repo, item):
    """Why the quote does not stand where it is said to stand; '' when it does; None when it cannot be checked here."""
    ref, quote = item['ref'], plain(item['quote'])
    if '\n' in quote:
        return 'a quote must stand on one line'
    if len(quote.strip()) < 8:
        return 'the quote is under 8 characters'
    if re.match(r'https?://', ref):
        return None
    if ref.startswith('commit:'):
        sha = ref[7:]
        full = repo.commit_id(sha) if re.fullmatch(r'[0-9a-f]{7,64}', sha) else None
        if full is None or git(repo.path, 'merge-base', '--is-ancestor', full, repo.commit) is None:
            return f'{ref} is not in the history of the pinned commit'
        said = git(repo.path, 'show', '-s', '--format=%B', full) or b''
        return '' if quote in said.decode('utf-8', 'replace') else f'the quote is not in the message of {ref}'
    place = re.fullmatch(r'(.+):(\d+)', ref)
    if not place:
        return f'"{ref}" must be path:line, commit:HASH or a web address'
    path, line = place[1], int(place[2])
    if path not in repo.files():
        return f'no file {path} at the pinned commit'
    text = repo.texts([path])[path]
    if text is None:
        return f'{path} is a link, a submodule, over {MAX_FILE} bytes or not in UTF-8'
    at = [n for n, row in enumerate(text.split('\n'), 1) if quote in row]
    if any(abs(n - line) <= NEAR for n in at):
        return ''
    return f'the quote is at line {at[0]} of {path}, not {line}' if at else f'the quote is not in {path}'


def place_of(repo, item):
    """Where the quote really stands, so that one line or one commit cited twice stays one place."""
    if item['ref'].startswith('commit:'):
        return repo.name, repo.commit_id(item['ref'][7:]) or item['ref']
    place = re.fullmatch(r'(.+):(\d+)', item['ref'])
    if place and not item['ref'].startswith('http') and quote_problem(repo, item) == '':
        rows = repo.texts([place[1]])[place[1]].split('\n')
        near = [n for n, row in enumerate(rows, 1) if plain(item['quote']) in row and abs(n - int(place[2])) <= NEAR]
        return repo.name, place[1], near[0]
    return repo.name, item['ref']


def search_problems(repo, item):
    out, compiled = [], {}
    for part in ('pattern', 'control'):
        expression = plain(item[part])
        if len(expression) > MAX_REGEX:
            out.append(f'search {part}: more than {MAX_REGEX} characters')
            continue
        try:
            compiled[part] = re.compile(expression, re.I | re.M)
        except (re.error, OverflowError, RecursionError) as error:
            out.append(f'search {part} "{item[part]}": {error}')
    if out:
        return out, []
    if any(compiled['control'].search(p) for p in PROBES) or not re.search(r'\w\w', re.sub(r'\\.', ' ', item['control'])):
        return [f'the control "{item["control"]}" fits almost anything, so it proves nothing: use a real word'], []
    if not all(isinstance(p, str) for p in item['paths']):
        return ['search paths must be text'], []
    for scope in item['paths']:
        if not repo.under([scope]):
            out.append(f'search path "{scope}" holds no file at the pinned commit')
    names = item.get('in') == 'names'
    hit, skipped = repo.search(compiled['pattern'], item['paths'], names)
    if hit:
        out.append(f'said to be absent, but "{item["pattern"]}" is at {hit}')
    if repo.search(compiled['control'], item['paths'], names)[0] is None:
        out.append(f'the control "{item["control"]}" finds nothing either, so the search proves nothing')
    return out, skipped


class Review:
    def __init__(self, folder, packs=True):
        self.dir = Path(folder)
        self.file = self.dir / 'review.json'
        self.data = load(self.file)
        out = []
        if shape(self.data, REVIEW, 'review.json', out):
            for i, entry in enumerate(self.data['repos']):
                shape(entry, REPO, f'review.json repos[{i}]', out)
            if any(not isinstance(p, str) for p in self.data['packs'] + self.data.get('private_terms', [])):
                out.append('review.json: packs and private_terms hold text only')
        if not out and len({e['name'] for e in self.data['repos']}) != len(self.data['repos']):
            out.append('review.json: two repositories have the same name')
        if not out and not self.data['repos']:
            out.append('review.json: no repositories')
        if out:
            raise Unreadable('\n'.join(out))
        self.repos = {e['name']: Repo(e) for e in self.data['repos']}
        for repo in self.repos.values():
            if repo.place_problem():
                raise Unreadable(repo.place_problem())
            here = Path(os.path.realpath(self.dir))
            if any(os.path.samefile(repo.path, p) for p in [here, *here.parents]) and git(repo.path, 'check-ignore', '-q', str(here)) is None:
                raise Unreadable(f'the review folder is inside {repo.name}, which must stay unchanged: move it out, or to a folder that Git ignores')
        real = [os.path.realpath(e['path']) for e in self.data['repos']]
        if len(set(real)) != len(real):
            raise Unreadable('review.json: two entries have the same path')
        self.questions = {}
        if not packs:
            return
        for name in self.data['packs']:
            pack = load(self.dir / name)
            try:
                for q in pack['questions']:
                    if not isinstance(q['id'], str) or not isinstance(q['ask'], str):
                        raise TypeError
                    if q['id'] in self.questions:
                        raise Unreadable(f'{name}: question {q["id"]} is there twice')
                    self.questions[q['id']] = q['ask']
            except (KeyError, TypeError):
                raise Unreadable(f'{name}: needs "questions", each with "id" and "ask"')
        if not self.questions:
            raise Unreadable('review.json: the packs hold no questions')

    def captures(self):
        return {name: self.dir / 'captures' / f'{name}.json' for name in self.repos}

    def check_capture(self, path, notes, expected=None):
        """The problems of one capture, and its records."""
        out, data = [], load(path)
        if not shape(data, {'repo': (str, True, None), 'commit': (str, True, None), 'records': (list, True, None)}, path.name, out):
            return out, []
        repo = self.repos.get(data['repo'])
        if repo is None:
            return [f'{path.name}: {data["repo"]} is not in review.json'], []
        if expected and data['repo'] != expected:
            return [f'{path.name}: holds the answers of {data["repo"]}'], []
        if data['commit'] != repo.commit:
            return [f'{path.name}: was made at {data["commit"][:12]}, the review is pinned at {repo.commit[:12]}'], []
        good = []
        for i, record in enumerate(data['records']):
            name = record.get('question', i) if isinstance(record, dict) else i
            where = f'{repo.name} {name}'
            if not shape(record, RECORD, where, out):
                continue
            good.append(record)
            if record['question'] not in self.questions:
                out.append(f'{where}: no such question')
            evidence, searches = record.get('evidence', []), record.get('searches', [])
            if record['answer'] == 'found' and not (evidence and record.get('shows')):
                out.append(f'{where}: found needs evidence, and "shows"')
            if record['answer'] == 'absent' and not searches:
                out.append(f'{where}: absent needs the searches that found nothing')
            if record['answer'] != 'absent' and searches:
                out.append(f'{where}: only absent takes searches')
            if record['answer'] == 'unclear' and not record.get('needs', '').strip():
                out.append(f'{where}: unclear needs "needs", what would settle it')
            for item in evidence:
                if shape(item, QUOTE, f'{where} evidence', out):
                    self.cite(repo, item, where, out, notes)
            for item in searches:
                if shape(item, SEARCH, f'{where} search', out):
                    bad, skipped = search_problems(repo, item)
                    out.extend(f'{where}: {b}' for b in bad)
                    if skipped:
                        notes.append(f'{where}: {len(skipped)} files were not searched (links, submodules, too large or not in UTF-8), such as {skipped[0]}')
        answered = {r['question'] for r in good}
        out.extend(f'{repo.name} {q}: no record' for q in self.questions if q not in answered)
        return out, good

    @staticmethod
    def cite(repo, item, where, out, notes):
        why = quote_problem(repo, item)
        if why is None:
            notes.append(f'{where}: not checked here, open it yourself: {item["ref"]}')
        elif why:
            out.append(f'{where}: {why}')

    def check_findings(self, notes):
        path = self.dir / 'findings.json'
        if not path.exists():
            notes.append('findings.json: not there yet')
            return []
        out, seen, data = [], set(), load(path)
        if not shape(data, {'findings': (list, True, None)}, path.name, out):
            return out
        for i, f in enumerate(data['findings']):
            where = f'finding {f.get("id", i) if isinstance(f, dict) else i}'
            if not shape(f, FINDING, where, out):
                continue
            if f['id'] in seen:
                out.append(f'{where}: the id is used twice')
            seen.add(f['id'])
            out.extend(f'{where}: no question {q}' for q in f['questions'] if not isinstance(q, str) or q not in self.questions)
            if not f['questions']:
                out.append(f'{where}: names no question')
            places = set()
            for item in f['evidence']:
                if not shape(item, CITED, f'{where} evidence', out):
                    continue
                if item['repo'] not in self.repos:
                    out.append(f'{where}: {item["repo"]} is not in review.json')
                    continue
                places.add(place_of(self.repos[item['repo']], item))
                self.cite(self.repos[item['repo']], item, where, out, notes)
            least = {'deliberate': (1, 'the recorded decision'), 'harmful': (1, 'the failure somebody saw'),
                     'contradictory': (2, 'both rules, from two places'), 'harmless': (1, 'the difference')}[f['verdict']]
            if len(places) < least[0]:
                out.append(f'{where}: {f["verdict"]} needs evidence of {least[1]}')
            if f['advice'] == 'change':
                if not f.get('cost', '').strip():
                    out.append(f'{where}: change needs its cost')
                if f['verdict'] == 'harmless':
                    out.append(f'{where}: a harmless difference is no reason for a change')
                if f['verdict'] == 'deliberate' and not f.get('reopens', '').strip():
                    out.append(f'{where}: this was decided on purpose, so "reopens" must say what is new since then')
            if (f['advice'] == 'change' or f['verdict'] in ('harmful', 'contradictory')) and not f.get('reread_by', '').strip():
                out.append(f'{where}: a second reader must open the evidence first ("reread_by")')
        return out


def pin(review):
    for entry in review.data['repos']:
        if entry.get('commit'):
            print(f'{entry["name"]}: stays at {entry["commit"][:12]}')
            continue
        ref = entry.get('ref', 'HEAD')
        head = git(entry['path'], 'rev-parse', '--verify', '--end-of-options', ref + '^{commit}')
        if head is None:
            raise Unreadable(f'{entry["name"]}: no commit {ref} in {entry["path"]}')
        entry['commit'] = head.decode().strip()
        print(f'{entry["name"]}: pinned at {entry["commit"][:12]}, {ref}')
    review.file.write_text(json.dumps(review.data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    return 0


def check(review, only=None):
    """Print the result, and give back the exit code and the records of each repository."""
    problems = [p for p in (r.problem() for r in review.repos.values()) if p]
    notes, records = [], {}
    if not problems:
        for name, path in ({'one': Path(only)} if only else review.captures()).items():
            if not path.exists():
                problems.append(f'{path.name}: no capture yet')
                continue
            bad, good = review.check_capture(path, notes, Path(only).stem if only else name)
            problems.extend(bad)
            records[name] = good
        if not only:
            problems.extend(review.check_findings(notes))
    for line in problems:
        print('problem: ' + line)
    for line in notes:
        print('note: ' + line)
    count = sum(len(r) for r in records.values())
    print(f'{"FAIL" if problems else "PASS"}: {len(records)} captures, {count} records, {len(problems)} problems, {len(notes)} notes')
    return (1 if problems else 0), records


def table(review):
    code, records = check(review)
    if code:
        return code
    def cell(text):
        return re.sub(r'\s+', ' ', text).replace('|', '\\|')
    rows = ['# What each repository does', '', 'Written by `review.py table`. Change the captures, not this file.', '',
            '| Question | ' + ' | '.join(cell(n) for n in records) + ' |', '|---' * (len(records) + 1) + '|']
    for q, ask in review.questions.items():
        cells = ['<br>'.join(f'{cell(r["label"])} ({r.get("shows", r["answer"]) if r["answer"] == "found" else r["answer"]})'
                             for r in found if r['question'] == q) for found in records.values()]
        rows.append(f'| **{q}** {cell(ask)} | ' + ' | '.join(cells) + ' |')
    (review.dir / 'table.md').write_text('\n'.join(rows) + '\n', encoding='utf-8')
    print(f'wrote {review.dir / "table.md"}')
    return 0


def remote_names(repo):
    """Hosts, owners and names in the addresses of all remotes, without a user or a token."""
    found = set()
    for remote in (git(repo.path, 'remote') or b'').decode('utf-8', 'replace').split():
        url = (git(repo.path, 'remote', 'get-url', remote) or b'').decode('utf-8', 'replace').strip()
        if url.startswith(('/', '.', 'file:')):
            found.add(re.sub(r'\.git/?$', '', url).rstrip('/').rsplit('/', 1)[-1])
            continue
        address = re.sub(r'\.git/?$', '', re.sub(r'^\w[\w+.-]*://', '', url))
        host, _, path = re.sub(r'^[^/]*@', '', address).replace(':', '/', 1).partition('/')
        found |= {x for x in [host.split(':')[0], *path.split('/')] if x and not x.isdigit()}
    return {x for x in found if x.lower() not in HOSTS}


def term_hits(term, text):
    """Where a name stands in the text, also written as blue-whale, BlueWhale, BLUEWHALE or over two lines."""
    words = [re.escape(w) for w in re.split(r'[\W_]+', plain(term)) if w]
    if max(map(len, words), default=0) < 2:
        yield from re.finditer(r'(?<!\w)' + re.escape(term) + r'(?!\w)', text, re.I)
        return
    for hit in re.finditer(r'(?:&nbsp;|[\W_]){0,12}'.join(words), text, re.I):
        before, after = text[:hit.start()][-1:], text[hit.end():][:1]
        first, last, capitals = hit[0][0], hit[0][-1], hit[0].isupper()
        starts = before.lower() == before.upper() or first.isupper()
        ends = after.lower() == after.upper() or capitals or last.islower() and after.isupper()
        if starts and ends:
            yield hit


def private_quotes(review, problems):
    """Every quote of a private repository, in captures and findings, with its place."""
    quotes, sources = {}, []
    for name, repo in review.repos.items():
        if repo.private:
            path = review.captures()[name]
            if path.exists():
                bad, records = review.check_capture(path, [], name)
                if repo.problem() or bad:
                    raise Unreadable(f'{path.name} has problems, such as: {repo.problem() or bad[0]}\nRun check first.')
                sources += [(name, r) for r in records]
            else:
                problems.append(f'{name}: no capture, so its quotes cannot be compared')
    path = review.dir / 'findings.json'
    if path.exists():
        sources += [(None, f) for f in load(path).get('findings', [])]
    for name, holder in sources:
        for item in holder.get('evidence', []):
            owner = name or item['repo']
            if review.repos[owner].private and len(item['quote'].strip()) >= 8:
                quotes[item['quote'].strip()] = f'{owner} {item["ref"]}'
    # What a public repository says as well is no secret.
    public = [r for r in review.repos.values() if not r.private and not r.problem()]
    return {q: ref for q, ref in quotes.items() if not any(r.search(re.compile(re.escape(q)), [])[0] for r in public)}


def names(review, files):
    """Names, commits and quotes of the private repositories, and home folders, in texts for the public."""
    problems, notes = [], []
    terms = set(review.data.get('private_terms', []))
    private = [r for r in review.repos.values() if r.private]
    shared = {x.lower() for r in review.repos.values() if not r.private for x in remote_names(r)}
    for repo in private:
        terms |= {repo.name, Path(repo.path).name} | {x for x in remote_names(repo) if x.lower() not in shared}
    terms = sorted(t for t in terms if t.strip())
    try:
        quotes = private_quotes(review, problems)
    except (AttributeError, KeyError, TypeError):
        raise Unreadable('a capture or findings.json has the wrong form: run check first')
    for file in files:
        try:
            text = plain(Path(file).read_text(encoding='utf-8'))
        except (OSError, ValueError) as error:
            raise Unreadable(f'{file}: {error}')
        hits = [(h.start(), f'names "{t}"') for t in terms for h in term_hits(t, text)]
        hits += [(h.start(), f'has the home folder {h[0]}') for h in HOME_PATH.finditer(text)]
        hits += [(h.start(), 'has a commit of a private repository') for h in re.finditer(r'(?<![0-9a-z])[0-9a-f]{7,64}(?![0-9a-z])', text, re.I)
                 if any(git(r.path, 'cat-file', '-e', h[0].lower() + '^{commit}') is not None for r in private)]
        def say(at, why):
            return f'{file}:{text.count(chr(10), 0, at) + 1}: {why}'
        problems += [say(at, why) for at, why in sorted(hits)]
        for quote, ref in quotes.items():
            # A quote may be wrapped, and each line of it may start with a mark such as "> ".
            for h in re.finditer(r'\s+(?:[>*#/|-]+\s+)*'.join(map(re.escape, plain(quote).split())), text, re.I):
                (problems if len(quote) >= 20 else notes).append(say(h.start(), f'quotes a private repository, {ref}: "{quote}"'))
    for line in problems:
        print('problem: ' + line)
    for line in notes:
        print('note: ' + line)
    print(f'{"FAIL" if problems else "PASS"}: {len(files)} texts, {len(terms)} private names, {len(quotes)} private quotes, {len(problems)} problems, {len(notes)} notes')
    if not problems:
        print('note: a number, a feature or a story can still point to a private repository. Read the text for that yourself.')
    return 1 if problems else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command', choices=('pin', 'check', 'table', 'names'))
    parser.add_argument('review_dir')
    parser.add_argument('files', nargs='*')
    args = parser.parse_args()
    if args.command == 'names' and not args.files or args.command in ('pin', 'table') and args.files or args.command == 'check' and len(args.files) > 1:
        parser.error('wrong number of files for ' + args.command)
    try:
        review = Review(args.review_dir, packs=args.command != 'pin')
        if args.command == 'pin':
            return pin(review)
        if args.command == 'check':
            return check(review, args.files[0] if args.files else None)[0]
        return table(review) if args.command == 'table' else names(review, args.files)
    except Unreadable as error:
        print(error, file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
