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
import re
import subprocess
import sys
from pathlib import Path

MAX_FILE = 2_000_000
NEAR = 3
ANSWERS = ('found', 'absent', 'unclear')
SHOWS = ('practice', 'rule', 'check', 'history')
VERDICTS = ('deliberate', 'harmless', 'harmful', 'contradictory')
ADVICE = ('keep', 'default', 'change')
HOME_PATH = re.compile(r'(?:/Users|/home)/[A-Za-z0-9._-]+|[A-Za-z]:\\Users\\[^\\\s]+')


class Unreadable(Exception):
    pass


def load(path):
    try:
        return json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError) as error:
        raise Unreadable(f'{path}: {error}')


def git(repo, *args, data=None):
    """The output of a git command that only reads, or None when it fails."""
    done = subprocess.run(['git', '--no-optional-locks', '-C', str(repo), *args], input=data, capture_output=True)
    return done.stdout if done.returncode == 0 else None


class Repo:
    """One repository at one commit."""

    def __init__(self, entry):
        self.name, self.path, self.commit = entry['name'], entry['path'], entry.get('commit') or ''
        self.private = entry['visibility'] == 'private'
        self._files, self._texts = None, {}

    def problem(self):
        if not re.fullmatch(r'[0-9a-f]{40}|[0-9a-f]{64}', self.commit):
            return f'{self.name}: no full commit is pinned, run pin'
        if git(self.path, 'cat-file', '-e', self.commit + '^{commit}') is None:
            return f'{self.name}: commit {self.commit[:12]} is not in {self.path}'
        return None

    def files(self):
        """Path to blob id, for ordinary files."""
        if self._files is None:
            self._files = {}
            for row in (git(self.path, 'ls-tree', '-r', '-z', '--full-tree', self.commit) or b'').split(b'\0'):
                if row:
                    meta, name = row.split(b'\t', 1)
                    mode, kind, blob = meta.split()
                    if kind == b'blob' and mode != b'120000':
                        self._files[name.decode('utf-8', 'replace')] = blob.decode()
        return self._files

    def texts(self, paths):
        """Path to text. None stands for a file that is no text or is too large to search."""
        missing = [p for p in paths if p not in self._texts]
        out = git(self.path, 'cat-file', '--batch', data=''.join(self.files()[p] + '\n' for p in missing).encode()) or b''
        at = 0
        for p in missing:
            end = out.index(b'\n', at)
            size = int(out[at:end].split()[2])
            raw, at = out[end + 1:end + 1 + size], end + size + 2
            self._texts[p] = None if b'\0' in raw[:8000] or size > MAX_FILE else raw.decode('utf-8', 'replace')
        return {p: self._texts[p] for p in paths}

    def under(self, scope):
        """The files in the named files and folders, or all."""
        wanted = [s.strip('/') for s in scope if s.strip('/') not in ('', '.')]
        return [p for p in self.files() if not wanted or any(p == w or p.startswith(w + '/') for w in wanted)]

    def search(self, pattern, scope, names=False):
        """First hit as path:line or None, and the files that were not searched. With names, only the paths are searched."""
        if names:
            return next((p for p in self.under(scope) if pattern.search(p)), None), []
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
    ref, quote = item['ref'], item['quote']
    if len(quote.strip()) < 8:
        return 'the quote is under 8 characters'
    if re.match(r'https?://', ref):
        return None
    if ref.startswith('commit:'):
        sha = ref[7:]
        if not re.fullmatch(r'[0-9a-f]{7,64}', sha) or git(repo.path, 'merge-base', '--is-ancestor', sha, repo.commit) is None:
            return f'{ref} is not in the history of the pinned commit'
        said = git(repo.path, 'show', '-s', '--format=%B', sha) or b''
        return '' if quote in said.decode('utf-8', 'replace') else f'the quote is not in the message of {ref}'
    place = re.fullmatch(r'(.+):(\d+)', ref)
    if not place:
        return f'"{ref}" must be path:line, commit:HASH or a web address'
    path, line = place[1], int(place[2])
    if path not in repo.files():
        return f'no file {path} at the pinned commit'
    text = repo.texts([path])[path]
    if text is None:
        return f'{path} is no text, or over {MAX_FILE} bytes'
    at = [n for n, row in enumerate(text.split('\n'), 1) if quote in row]
    if any(abs(n - line) <= NEAR for n in at):
        return ''
    return f'the quote is at line {at[0]} of {path}, not {line}' if at else f'the quote is not in {path}'


def search_problems(repo, item):
    out, compiled = [], {}
    for part in ('pattern', 'control'):
        try:
            compiled[part] = re.compile(item[part], re.I | re.M)
        except re.error as error:
            out.append(f'search {part} "{item[part]}": {error}')
    if out:
        return out, []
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
    def __init__(self, folder):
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
        self.questions = {}
        for name in self.data['packs']:
            pack = load(self.dir / name)
            try:
                for q in pack['questions']:
                    if q['id'] in self.questions:
                        raise Unreadable(f'{name}: question {q["id"]} is there twice')
                    self.questions[q['id']] = q['ask']
            except (KeyError, TypeError):
                raise Unreadable(f'{name}: needs "questions", each with "id" and "ask"')
        if not self.questions:
            raise Unreadable('review.json: the packs hold no questions')

    def captures(self):
        return {name: self.dir / 'captures' / f'{name}.json' for name in self.repos}

    def check_capture(self, path, notes):
        """The problems of one capture, and its records."""
        out, data = [], load(path)
        if not shape(data, {'repo': (str, True, None), 'commit': (str, True, None), 'records': (list, True, None)}, path.name, out):
            return out, []
        repo = self.repos.get(data['repo'])
        if repo is None:
            return [f'{path.name}: {data["repo"]} is not in review.json'], []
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
                        notes.append(f'{where}: {len(skipped)} files were not searched (no text, or too large), such as {skipped[0]}')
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
            out.extend(f'{where}: no question {q}' for q in f['questions'] if q not in self.questions)
            cited = 0
            for item in f['evidence']:
                if not shape(item, CITED, f'{where} evidence', out):
                    continue
                if item['repo'] not in self.repos:
                    out.append(f'{where}: {item["repo"]} is not in review.json')
                    continue
                cited += 1
                self.cite(self.repos[item['repo']], item, where, out, notes)
            least = {'deliberate': (1, 'the recorded decision'), 'harmful': (1, 'the failure somebody saw'),
                     'contradictory': (2, 'both rules')}.get(f['verdict'])
            if least and cited < least[0]:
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


def check(review, only=None, quiet=False):
    """Print the result, and give back the exit code and the records of each repository."""
    problems = [p for p in (r.problem() for r in review.repos.values()) if p]
    notes, records = [], {}
    if not problems:
        for name, path in ({'one': Path(only)} if only else review.captures()).items():
            if not path.exists():
                problems.append(f'{path.name}: no capture yet')
                continue
            bad, good = review.check_capture(path, notes)
            problems.extend(bad)
            records[name] = good
        if not only:
            problems.extend(review.check_findings(notes))
    for line in problems:
        print('problem: ' + line)
    if not quiet:
        for line in notes:
            print('note: ' + line)
    count = sum(len(r) for r in records.values())
    print(f'{"FAIL" if problems else "PASS"}: {len(records)} captures, {count} records, {len(problems)} problems, {len(notes)} notes')
    return (1 if problems else 0), records


def table(review):
    code, records = check(review, quiet=True)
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


def names(review, files):
    """Names, addresses and quotes of the private repositories, and home folders, in texts for the public."""
    terms, quotes = set(review.data.get('private_terms', [])), {}
    for name, repo in review.repos.items():
        if not repo.private:
            continue
        terms |= {name, Path(repo.path).name}
        remote = git(repo.path, 'remote', 'get-url', 'origin')
        if remote:
            terms.add(re.sub(r'\.git$', '', remote.decode().strip()).replace(':', '/').rsplit('/', 1)[-1])
        capture = review.captures()[name]
        if capture.exists():
            for record in load(capture).get('records', []):
                quotes.update({e['quote'].strip(): f'{name} {e["ref"]}' for e in record.get('evidence', []) if len(e['quote'].strip()) >= 20})
    public = [r for r in review.repos.values() if not r.private and not r.problem()]
    # What a public repository says as well is no secret.
    quotes = {q: ref for q, ref in quotes.items() if not any(r.search(re.compile(re.escape(q)), [])[0] for r in public)}
    patterns = [(t, re.compile(r'(?<!\w)' + re.escape(t) + r'(?!\w)', re.I)) for t in sorted(terms) if t.strip()]
    hits = 0
    for file in files:
        try:
            text = Path(file).read_text(encoding='utf-8')
        except (OSError, ValueError) as error:
            raise Unreadable(f'{file}: {error}')
        for n, line in enumerate(text.split('\n'), 1):
            why = [f'names "{t}"' for t, p in patterns if p.search(line)]
            why += [f'quotes a private repository, {ref}: "{q}"' for q, ref in quotes.items() if q in line][:1]
            why += [f'has the home folder {m}' for m in HOME_PATH.findall(line)]
            for w in why:
                hits += 1
                print(f'problem: {file}:{n}: {w}')
    print(f'{"FAIL" if hits else "PASS"}: {len(files)} texts, {len(patterns)} private names, {len(quotes)} private quotes, {hits} problems')
    if not hits:
        print('note: a number, a feature or a story can still point to a private repository. Read the text for that yourself.')
    return 1 if hits else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command', choices=('pin', 'check', 'table', 'names'))
    parser.add_argument('review_dir')
    parser.add_argument('files', nargs='*')
    args = parser.parse_args()
    if args.command == 'names' and not args.files or args.command in ('pin', 'table') and args.files or args.command == 'check' and len(args.files) > 1:
        parser.error('wrong number of files for ' + args.command)
    try:
        review = Review(args.review_dir)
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
