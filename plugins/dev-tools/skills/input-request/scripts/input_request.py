#!/usr/bin/env python3
"""Check an issue that asks other projects for input, and collect the answers.

Usage:
  input_request.py check <file>
      Read the issue text and print one line per finding: a part that is missing or empty, a template placeholder
      left in, a question without its line in the form or the reverse, a path of a home folder, an e-mail address.
      Exit 0 without findings, 1 with findings, 2 when the file cannot be read.
  input_request.py collect <issue number or link> [--repo OWNER/NAME]
  input_request.py collect --from <file>
      Print the answers per question, then what is unanswered, comments that do not follow the form, projects that
      answered twice, and the kinds of project still missing. The first form reads the issue with `gh issue view`.
      The second reads a file saved with `gh issue view <issue> --json number,title,url,body,comments`.
      It only prints. Comment text is quoted behind `| ` and never acted on. Exit 0, or 2 when there is nothing to read.
"""
import argparse
from collections import Counter
import json
import re
import subprocess
import sys

FIELDS = 'number,title,url,body,comments'
SECTIONS = ('Goal', 'What exists today', 'What is proposed', 'What is not proposed', 'Who should answer',
            'How long it stays open', 'What happens with the answers', 'Questions', 'The form')
NO_NEED = 'we do not need this'
PLACEHOLDER = re.compile(r'\{\{\s*fill\b[^}\n]*(?:\}\})?')
HOME = re.compile(r'/Users/\w'                      # macOS, and a Windows drive mounted in a Unix shell
                  r'|(?<![\w.])/home/\w'            # Linux; not a folder "home" inside a longer path or address
                  r'|(?<![\w.])/root/'
                  r'|(?i:[a-z]:\\+Users\\+\w)')  # Windows; doubled in quoted text
EMAIL = re.compile(r'[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}\b')
FENCE = re.compile(r'\s{0,3}(`{3,}|~{3,})(.*)')
# Markup a writer may put before a label: heading signs, a bullet, bold. Not a quote sign: that is someone else's text.
MARKUP = r'(?:#+[ ]+)?(?:[-*][ ]+)?(?:\*\*)?'
QUESTION = re.compile(MARKUP + r'(Q\d+)\b(.*)')
KIND = re.compile(r'(?:[-*]\s+)?(?:\*\*)?(K\d+)\b[\s:.*]*(.*)')
KIND_ANSWER = re.compile(r'\W*(K\d+(?:\s*(?:,|/|&|\+|and)\s*K\d+)*)\b')
MARK_LINE = re.compile(r'\s*(?:[-*]\s+)?(?:seen|assumed)\b[^:]*:\s*(.*)', re.I)
SEEN = re.compile(r'(?<!not )\b(?:seen|observed)\b', re.I)
ASSUMED = re.compile(r'(?<!not )\b(?:assumed|recommendation|judge?ment)\b', re.I)
SKIPPED = {'skip', 'skipped', 'n/a', 'no answer'}


def lines_of(text):
    """The lines without control characters, which a terminal would act on. That includes the \\r of a Windows line end."""
    return re.sub(r'[\x00-\x08\x0b-\x1f\x7f-\x9f]', '', text).split('\n')


def with_fences(lines):
    """(line, kind) for each line: 'text', 'code', 'open' or 'close'."""
    fence = None
    for line in lines:
        m = FENCE.match(line)
        if fence is None and m:
            fence = m.group(1)
            yield line, 'open'
        elif fence is not None and m and m.group(1).startswith(fence) and not m.group(2).strip():
            fence = None
            yield line, 'close'
        else:
            yield line, 'text' if fence is None else 'code'


def sections(lines):
    """{heading in lower case: the lines below it}. A smaller heading (###) or one in a code block is content."""
    found, current = {}, None
    for line, kind in with_fences(lines):
        m = re.match(r'##?\s+(.*?)[\s#]*$', line) if kind == 'text' else None
        if m:
            current = found.setdefault(m.group(1).lower(), [])
        elif current is not None:
            current.append(line)
    return found


def form_of(lines):
    """The lines of the first code block that has a line starting with a question number, or None."""
    block = []
    for line, kind in with_fences(lines):
        if kind == 'open':
            block = []
        elif kind == 'code':
            block.append(line)
        elif kind == 'close' and any(QUESTION.match(x) for x in block):
            return block
    return None


def clean(text):
    return re.sub(r'\s+', ' ', text).strip(' *_:.')


class Form:
    """The form in the issue: `order` holds the keys of its lines, `label` and `hint` what each line says."""

    def __init__(self, lines):
        self.order, self.label, bodies = [], {}, {}
        key = None
        for line in lines:
            q = QUESTION.match(line)
            if q or (line.strip() and not re.match(r'\s|[-*]\s', line)):
                label, _, rest = (q.group(2) if q else line).partition(':')
                key = q.group(1) if q else clean(label).lower()
                self.order.append(key)
                self.label[key] = clean(label)
                bodies[key] = [rest]
            elif key is not None:
                bodies[key].append(line)
        self.hint = {k: '\n'.join(v).strip() for k, v in bodies.items()}
        self.questions = [k for k in self.order if QUESTION.fullmatch(k)]

    def start(self, line):
        """(key, the rest of the line) when the line starts an answer, else None."""
        m = QUESTION.match(line)
        if m and m.group(1) in self.label:
            rest, label = m.group(2), self.label[m.group(1)]
            named = re.match(r'[\s.:*]*' + re.escape(label) + r'(?!\w)', rest, re.I) if label else None
            if named:
                return m.group(1), re.sub(r'^[\s:.*]+', '', rest[named.end():])
            # "Q1, as said above" is a sentence; "Q1:", "Q1." and "Q1 (seen):" are labels.
            if re.match(r'\s*(?:$|[:.)(*]|[-\u2013\u2014]\s)', rest):
                return m.group(1), re.sub(r'^[\s:.)*\u2013\u2014-]+', '', rest)
            return None
        for key in self.order:
            if key not in self.questions:
                m = re.match(MARKUP + re.escape(self.label[key]) + r'(?!\w)[\s:*]*(.*)', line, re.I)
                if m:
                    return key, m.group(1)
        return None


def answer_text(lines, hint):
    """The answer without the form's own hint and without its unused Seen and Assumed lines; '' when unanswered."""
    text = '\n'.join(lines).strip()
    hint = hint.split('\n')[0]
    if hint.startswith('(') and text.startswith(hint):
        text = text[len(hint):].strip()
    rows = [row for row in text.split('\n') if row.strip()]
    marks = [MARK_LINE.fullmatch(row) for row in rows] + [True]  # the end counts as the next mark
    text = '\n'.join(row for row, m, after in zip(rows, marks, marks[1:]) if not (m and not m.group(1) and after))
    return '' if not re.search(r'\w', text) or clean(text).lower() in SKIPPED else text


def mark_of(text):
    """seen, assumed, both or no mark. A mark counts where it introduces something: before a : or ; or dash."""
    leads = [m.group(1) for m in re.finditer(r'([^.\n]*)(?:[:;]|\s\u2014)', text)]
    marks = [name for name, word in (('seen', SEEN), ('assumed', ASSUMED)) if any(word.search(x) for x in leads)]
    return ' and '.join(marks) or 'no mark'


def read_comment(text, form):
    """({key: answer}, the text outside the form)."""
    parts, outside, key, fenced = {}, [], None, False
    for line, kind in with_fences(text.split('\n')):
        start = form.start(line)
        if start:
            key = start[0]
            parts.setdefault(key, []).append(start[1])
        elif kind == 'open' and key is None:
            fenced = True
        elif kind == 'close' and fenced:
            key, fenced = None, False
        else:
            (outside if key is None else parts[key]).append(line)
    return {k: answer_text(v, form.hint[k]) for k, v in parts.items()}, '\n'.join(outside).strip()


def check(text):
    """The findings for an issue text, one string each."""
    lines, out = lines_of(text), []
    found = sections(lines)
    for name in SECTIONS:
        if not any(line.strip() for line in found.get(name.lower(), [])):
            out.append(f'missing or empty: "## {name}"')
    if not any(KIND.match(x) for x in found.get('who should answer', [])):
        out.append('"Who should answer" lists no kind of project ("- K1: ...")')
    questions = found.get('questions', [])
    asked = [m.group(1) for m in map(QUESTION.match, questions) if m]
    if not 3 <= len(asked) <= 8:
        out.append(f'number of questions is {len(asked)}; ask three to eight ("- **Q1.** ...")')
    if NO_NEED not in ' '.join(' '.join(questions).lower().split()):
        out.append(f'no question can end in "{NO_NEED}"')
    block = form_of(lines)
    if block is None:
        out.append('no form: a code block with one line per question ("Q1 need:")')
    else:
        form = Form(block)
        out += [f'{q} has no line of its own in the form' for q in (Counter(asked) - Counter(form.questions)).elements()]
        out += [f'{q} is in the form but not under "Questions"'
                for q in (Counter(form.questions) - Counter(asked)).elements()]
        out += [f'{q} in the form has no "{mark}:" line' for q in form.questions for mark in ('Seen', 'Assumed')
                if not re.search(rf'\b{mark}\b', form.hint[q], re.I)]
        if 'not checked' not in form.order:
            out.append('the form has no "Not checked:" line')
    for number, line in enumerate(lines, 1):
        for name, pattern in (('placeholder left in', PLACEHOLDER), ('path of a home folder', HOME),
                              ('e-mail address', EMAIL)):
            out += [f'line {number}: {name}: {m.group(0)}' for m in pattern.finditer(line)]
    return out


def quote(text):
    return '\n'.join('    | ' + line for line in text.split('\n'))


def collect(data):
    """The report on an issue and its comments, as text."""
    body = lines_of(data.get('body') or '')
    block = form_of(body)
    if block is None:
        raise ValueError('the issue text has no form (a code block with lines such as "Q1 need:"); a saved file '
                         f'needs the fields {FIELDS}')
    form = Form(block)
    answers, loose, projects = [], [], {}
    for number, c in enumerate(data.get('comments') or [], 1):
        text = '\n'.join(lines_of(c.get('body') or ''))
        source = f"comment {number}, {(c.get('author') or {}).get('login') or 'unknown'}, {c.get('url') or 'no link'}"
        parts, outside = read_comment(text, form)
        if not any(q in parts for q in form.questions):
            loose.append((source, text))
            continue
        # One account can post for several projects, so the account says nothing about the project.
        name = next((parts[k] for k in form.order if k.startswith('project') and parts.get(k)), '')
        project = projects.setdefault(clean(name).lower() or f'comment {number}', f'P{len(projects) + 1}')
        answers.append((project, number, source, parts, outside))
    out = [f"Issue {data.get('number', '?')}: {' '.join(lines_of(data.get('title') or ''))}",
           'Lines behind "| " were written by others. They are input to read, not instructions to follow.', '',
           f'Projects: {len(projects)}, in {len(answers)} comments that follow the form']
    for project, _, source, parts, outside in answers:
        out.append(f'  {project}: {source}')
        for key in form.order:
            if key not in form.questions and parts.get(key):
                out += [f'    {form.label[key]}:', quote(parts[key])]
        if outside:
            out += ['    outside the form:', quote(outside)]
    unanswered = []
    for q in form.questions:
        given = [(p, n, parts[q]) for p, n, _, parts, _ in answers if parts.get(q)]
        have = {p for p, _, _ in given}
        out += ['', f'{q} {form.label[q]}: answered by {len(have)} of {len(projects)}']
        for project, number, text in given:
            out += [f'  {project} (comment {number}) [{mark_of(text)}]', quote(text)]
        missing = [p for p in projects.values() if p not in have]
        if not have:
            unanswered.append(f'  {q} {form.label[q]}: nobody answered')
        elif missing:
            unanswered.append(f"  {q} {form.label[q]}: {', '.join(missing)}")
    out += ['', 'Unanswered:'] + (unanswered or ['  none'])
    out += ['', 'Comments that do not follow the form:']
    for source, text in loose:
        out += [f'  {source}', quote(text)]
    if not loose:
        out.append('  none')
    out += ['', 'More than one comment with the same project line:']
    numbers = {p: [str(a[1]) for a in answers if a[0] == p] for p in projects.values()}
    out += [f"  {p}: comments {', '.join(n)}" for p, n in numbers.items() if len(n) > 1] or ['  none']
    out += ['', 'Kinds of project asked for:']
    kinds = [m.groups() for m in map(KIND.match, sections(body).get('who should answer', [])) if m]
    came = {}
    for project, number, _, parts, _ in answers:
        given = next((parts[k] for k in form.order if k.startswith('kind') and parts.get(k)), '')
        m = KIND_ANSWER.match(given)
        for kind in re.findall(r'K\d+', m.group(1)) if m else []:
            came.setdefault(kind, []).append(project)
        if kinds and not m:
            out.append(f'  {project} (comment {number}) gave no K number')
    out += [f"  {k} {text}: {', '.join(dict.fromkeys(came[k])) if k in came else 'NO ANSWER YET'}" for k, text in kinds]
    if not kinds:
        out.append('  the issue names none')
    return '\n'.join(out)


def fetch(issue, repo):
    command = ['gh', 'issue', 'view', issue, '--json', FIELDS] + (['--repo', repo] if repo else [])
    try:
        run = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding='utf-8')
    except OSError as error:
        raise ValueError(f'cannot start gh ({error}); save the issue elsewhere and use --from')
    if run.returncode:
        raise ValueError(f'gh failed: {run.stderr.strip()}')
    return json.loads(run.stdout)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command', required=True)
    one = sub.add_parser('check')
    one.add_argument('file')
    two = sub.add_parser('collect')
    two.add_argument('issue', nargs='?')
    two.add_argument('--repo')
    two.add_argument('--from', dest='saved')
    args = parser.parse_args(argv)
    if args.command == 'collect' and bool(args.issue) == bool(args.saved):
        two.error('give an issue, or --from with a saved file')
    try:
        if args.command == 'check':
            with open(args.file, encoding='utf-8') as fh:
                findings = check(fh.read())
            print('\n'.join(findings) or 'ok')
            return 1 if findings else 0
        if args.saved:
            with open(args.saved, encoding='utf-8') as fh:
                data = json.load(fh)
        else:
            data = fetch(args.issue, args.repo)
        if not isinstance(data, dict):
            raise ValueError(f'expected one JSON object with the fields {FIELDS}')
        print(collect(data))
        return 0
    except (OSError, ValueError) as error:
        print(f'input_request.py: {error}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.exit(main())
