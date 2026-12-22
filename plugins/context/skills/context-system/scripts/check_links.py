#!/usr/bin/env python3
"""Check that every link and every path a corpus names resolves, and that every shipped file is named somewhere.

Usage: check_links.py [--root DIR] [--skip DIR,DIR] [--orphans DIR,DIR] [--also DIR,DIR] [--routes [ENTRY]] [--fragments]
                      [--strict]

Three rules over the text files under --root (default: the current directory):

  broken-link   A Markdown link outside a code fence whose relative target does not exist.
  stale-path    A path written in prose, a comment or a message that starts with one of the root's own top-level
                directories and names no file. This is what a moved reference leaves behind.
  example-link  (warning) A Markdown link inside a code fence that does not resolve: say it is an illustration,
                without a link, or point it at a real file.
  unreferenced  (warning) A file under --orphans (default: every top-level directory except tests, fixtures and
                evals) that no other file names, or a Markdown file at the root that no other file names. The
                files a host or a convention names are never reported (AGENTS.md, CLAUDE.md, CLAUDE.local.md,
                CONTEXT.md, GEMINI.md, SKILL.md and any README, INDEX, LICENSE, CHANGELOG or CONTRIBUTING).
                Where the root has none of those, a root file that names another file may be the entry under a name
                of its own, so it is not reported either. With
                --orphans, the root is checked only when the list holds a dot (`--orphans .,docs`).

What it does not look at: only files under --root with a text suffix (.md, .py, .yaml, .yml, .json, .txt, .toml) are
read, so a shell script, a build file or anything outside the root that names a file is not seen. A file reported as
unreferenced may still have such a reader; `check_move.py --consumers DIR` searches a folder outside the root for one.

Files under tests, fixtures and evals hold deliberate bad cases: their text is not scanned and they are not checked as
orphans, but a file they name counts as named.

In a Git repository a file that Git ignores and does not track is left out as well, for every rule and for --routes and
--fragments: it is not the project's own, so it is not read, not counted as naming a file, not reported as an orphan,
and its folder adds no path prefix. Git's own answer decides (.gitignore files, .git/info/exclude and the user's global
excludes), never a folder's name: an untracked file that no pattern matches is read, and so is a tracked file that a
pattern matches. A link or a path that names a left-out file still resolves, because the file exists. The last line says
how many files were left out and why; the exit code does not depend on it. A --root below the repository's top folder
whose every file is ignored (a build output) is read in full, since it was named on purpose. Outside a Git repository,
or where Git is missing or fails, nothing is left out.

Links with a scheme (https:, mailto:) are not checked, and fragments only with --fragments. The fragment and then the
query are cut from a link as written, and the path left is percent-decoded once: C%231.md is the file `C#1.md`, and
C%25231.md is `C%231.md`. A path holding a placeholder as written (<, >, *, {)
is not checked. --skip names directories to leave out entirely (default: .git, __pycache__, node_modules).
--also names top-level directories that are not under the root but whose paths must still not be written, such as the
folders a package leaves out.

--routes ENTRY (opt-in, default AGENTS.md) adds a reachability check for a repository that declares agent routes.
Declared guidance is every file named like an entry or a folder file (AGENTS.md, CLAUDE.md, CONTEXT.md, INDEX.md,
INSTRUCTIONS.md, CONTRIBUTING.md, SKILL.md, GEMINI.md) under the root, under a tests folder too, but not under a
fixtures folder, whose content may be invalid on purpose. From ENTRY it follows Markdown links
only out of guidance files, resolving each relative to the file that holds it; a file's identity is its
root-relative path, so two CONTEXT.md files are two files, and a file already visited ends the walk (cycles end).
A link to any other file (source, a README, a fixture) is an endpoint: it must exist, and it is not followed.
A link inside a code fence (backticks or tildes), an inline code span or an HTML comment, on one line or several, is a
literal example and no route; a link beside one still counts, text after a closing --> included.

  unreachable   A declared guidance file no route from ENTRY reaches, cycles of detached files included. A link from
                a README or other non-guidance file does not count.
  broken-route  A link in a routed guidance file whose target does not exist.
  route-entry   ENTRY does not exist.

Static reachability shows a route exists; it is not evidence that a fresh agent followed it (run a route trial).

--fragments (opt-in) checks the #fragment of every local link in a Markdown file (outside code fences and inline code
spans, so literal examples stay inert) and of every <a>/<area> href in an HTML file (.html, .htm). A same-page link
(#apply) is checked against its own file; a query (page.html?tab=2#apply) is dropped before the path resolves; a
fragment matches as written or percent-decoded, case-sensitive. Static targets only: no page script is ever run.

  Markdown targets: each ATX or setext heading gets the GitHub-style slug of its text (links and images reduced to
  their text, inline HTML tags dropped, lowercased, every character that is not a letter, digit, underscore, hyphen
  or space removed, each space turned into a hyphen); a repeated slug gets -1, -2 and so on in document order. An
  inline HTML id or name attribute outside a code fence is an anchor too.
  HTML targets: every id attribute, the name of an <a>, and #top. Markup inside <script>, comments and escaped
  text (&lt;a id=...&gt;) is not an element and names no anchor.

  broken-fragment      A fragment the static target does not define, or a fragment link from HTML to a file that
                       does not exist. The line names the referring file and line, the target path and the fragment.
  duplicate-id         An HTML file that gives two elements one id: a link to it is ambiguous.
  unverified-fragment  (warning) A fragment the scanner cannot settle statically: the target is not Markdown or HTML,
                       it is a text fragment (#:~:text=), or the HTML page runs scripts that may create the id.
  runtime-fragment     (note, never fails) The page declares that a runtime check covers its dynamic anchors, with
                       <meta name="check-links:runtime-anchors" content="PATH">; PATH resolves from the page, then the
                       root. The check is not run here, so running it is a separate step. A PATH that names no
                       file in either place (a directory is not a file) is an unverified-fragment warning instead.

Each finding is one line: SEVERITY RULE FILE:LINE: problem. Fix: fix.
Exit 0 when there are no errors (warnings allowed unless --strict; notes never count), 1 on errors, 2 when --root cannot be read.
Standard library only; runs on Python 3.9.
"""
import argparse
import functools
import os
import re
import subprocess
import sys
from collections import namedtuple
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote

TEXT = {'.md', '.py', '.yaml', '.yml', '.json', '.txt', '.toml'}
SKIP = ('.git', '__pycache__', 'node_modules')
ENTRY_NAMES = {'agents.md', 'claude.md', 'claude.local.md', 'context.md', 'gemini.md', 'skill.md', 'index.md', 'instructions.md',
               'contributing.md'}
ENTRY_STEMS = ('readme', 'index', 'license', 'changelog', 'contributing')  # a root file whose name starts with one of these
EXAMPLES = ('tests', 'fixtures', 'evals')  # hold deliberate bad cases: not scanned, not checked as orphans; they still count as referrers
LINK = re.compile(r'(?<!\\)(?:\\\\)*\[(?:\\.|[^\]\\\n])*\]\(([^)\s]+)\)')  # a backslash escapes a bracket
PLACEHOLDER = re.compile(r'[<>*{}]')


class Finding(namedtuple('Finding', 'severity rule where problem fix')):
    def line(self):
        return f'{self.severity} {self.rule} {self.where}: {self.problem} Fix: {self.fix}'


def raw_path(link):
    """The path of a link as written: fragment and query are cut before anything is decoded."""
    return link.split('#', 1)[0].split('?', 1)[0]


def rewrite_targets(text, new):
    """Replace each Markdown link's target with new(target)."""
    return LINK.sub(lambda m: m.group(0)[:m.start(1) - m.start()] + new(m.group(1)) + ')', text)


def git_ignored(root):
    """(paths Git ignores under root, whether root is the repository's top folder); (empty, False) without a usable repository.

    Paths are root-relative; one that ends with a slash is a whole folder (a nested repository or worktree).
    """
    env = {k: v for k, v in os.environ.items() if k not in ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_PREFIX')}  # a hook sets these
    out = []
    for args in (('rev-parse', '--show-cdup'), ('ls-files', '--others', '--ignored', '--exclude-standard', '-z')):
        try:
            r = subprocess.run(['git', *args], cwd=root, env=env, stdin=subprocess.DEVNULL, capture_output=True)
        except OSError:
            return frozenset(), False
        if r.returncode:
            return frozenset(), False
        out.append(os.fsdecode(r.stdout))
    return frozenset(x for x in out[1].split('\0') if x), not out[0].strip()


@functools.lru_cache(maxsize=None)
def partition(root, skip):
    """(the project's own files, the files left out because Git ignores them), both under root and outside the skip folders."""
    files = sorted(p for p in root.rglob('*') if p.is_file() and not set(p.relative_to(root).parts[:-1]) & set(skip)
                   and p.name != '.DS_Store')
    ignored, top = git_ignored(root)
    folders = tuple(x for x in ignored if x.endswith('/'))
    out = {p for p in files if p.relative_to(root).as_posix() in ignored or p.relative_to(root).as_posix().startswith(folders)}
    if not top and len(out) == len(files):
        out = set()  # the caller named an ignored folder as the root: read it
    return [p for p in files if p not in out], out


def files_under(root, skip):
    return partition(root, skip)[0]


def check(root, skip=SKIP, orphans=None, also=()):
    files = files_under(root, skip)
    tops = sorted({p.relative_to(root).parts[0] for p in files if len(p.relative_to(root).parts) > 1} | set(also))
    path_token = re.compile(r'(?<![\w./-])((?:%s)/[\w./-]*\.\w+)' % '|'.join(map(re.escape, tops))) if tops else None
    findings, texts = [], {}
    for f in files:
        if f.suffix not in TEXT:
            continue
        try:
            texts[f] = f.read_text(encoding='utf-8')
        except (OSError, UnicodeDecodeError):
            continue
    for f, text in texts.items():
        rel, fenced = f.relative_to(root), False
        if rel.parts[0] in EXAMPLES:
            continue
        for n, line in enumerate(text.split('\n'), 1):
            if f.suffix == '.md' and line.lstrip().startswith('```'):
                fenced = not fenced
                continue
            where = f'{rel}:{n}'
            if f.suffix == '.md':
                for m in LINK.finditer(line):
                    target = raw_path(m.group(1))
                    if not target or re.match(r'[a-z][a-z0-9+.-]*:', target, re.I) or PLACEHOLDER.search(target):
                        continue
                    if (f.parent / unquote(target)).exists():
                        continue
                    if fenced:
                        findings.append(Finding('WARNING', 'example-link', where, f'link to {target} in an example does not resolve.',
                                                'name the path without a link and say it is an illustration, or link a real file.'))
                    else:
                        findings.append(Finding('ERROR', 'broken-link', where, f'link to {target} does not resolve.',
                                                'point it at the file\'s present path, or remove the link.'))
            if path_token is None or fenced:
                continue
            if f.suffix == '.md':  # an encoded target is no written path; the link rule above resolves it
                line = rewrite_targets(line, lambda t: '' if '%' in t else t)
            for m in path_token.finditer(line):
                token = m.group(1).rstrip('.')
                if PLACEHOLDER.search(token) or (root / token).exists() or (f.parent / token).exists():
                    continue
                findings.append(Finding('ERROR', 'stale-path', where, f'{token} names no file under the root.',
                                        'write the file\'s present path.'))
    named = {f: rewrite_targets(text, lambda t: unquote(raw_path(t))) if f.suffix == '.md' else text for f, text in texts.items()}
    scope = orphans if orphans is not None else [t for t in tops if t not in EXAMPLES]
    is_entry = lambda p: p.name.lower() in ENTRY_NAMES or p.name.lower().startswith(ENTRY_STEMS)  # noqa: E731
    has_entry = any(is_entry(p) for p in files if len(p.relative_to(root).parts) == 1)
    for f in files:
        rel = f.relative_to(root)
        if len(rel.parts) < 2:
            name = f.name.lower()
            if f.suffix != '.md' or name in ENTRY_NAMES or name.startswith(ENTRY_STEMS) or (orphans is not None and '.' not in orphans):
                continue
            if not has_entry and any(other.name in named.get(f, '') for other in files if other != f):
                continue  # no recognised entry at the root, and it names another file: possibly the entry
        elif rel.parts[0] not in scope:
            continue
        if not any(f.name in text for other, text in named.items() if other != f):
            findings.append(Finding('WARNING', 'unreferenced', str(rel), 'no other file names it.',
                                    'link it from the file that uses it, or remove it; a reader outside the corpus is not seen here '
                                    '(check_move.py --consumers DIR finds one).'))
    return findings


GUIDANCE = ENTRY_NAMES - {'claude.local.md'}
FIXTURES = ('fixtures',)  # content here may be invalid on purpose: not declared guidance, never followed into


CONTAINER = r'(?:[ \t]*(?:>|(?:[-*+]|\d{1,9}[.)])[ \t]))*[ \t]*'  # block quote and list item markers
FENCE = re.compile(rf'({CONTAINER})(`{{3,}}(?=[^`]*$)|~{{3,}})')
COMMENT = re.compile(rf'{CONTAINER}<!--')
BLOCK_START = re.compile(r'[ \t>]*(?:(?:[-*+]|\d{1,9}[.)])[ \t]|#{1,6}(?:[ \t]|$)|\|)')  # a list item, heading or table row
INERT = re.compile(r'\\.|`+|<!--')


def blank(text):
    return re.sub(r'[^\n]', ' ', text)


def mask_inline(text):
    """Blank the code spans and closed comments of one block of text."""
    out, pos = [], 0
    while True:
        m = INERT.search(text, pos)
        if not m:
            return ''.join(out) + text[pos:]
        close = None  # an escaped character opens nothing
        if m.group() == '<!--':
            close = re.compile('-->').search(text, m.start() + 2)
        elif m.group()[0] == '`':
            close = re.compile(rf'(?<!`){m.group()}(?!`)').search(text, m.end())
        end = close.end() if close else m.end()
        out += [text[pos:m.start()], blank(text[m.start():end]) if close else text[m.start():end]]
        pos = end


def visible_text(text):
    """The text with code fences, code spans and HTML comments blanked, line for line.

    A comment that starts a line runs to its --> or the end of the file; one inside a paragraph, like a code span, must
    close in that paragraph, or it is plain text.
    """
    out, block, fence, quoted, comment = [], [], None, False, False

    def flush():
        if block:
            out.extend(mask_inline('\n'.join(block)).split('\n'))
            block.clear()

    for line in text.split('\n'):
        if fence and not (quoted and not line.lstrip().startswith('>')):
            if re.fullmatch(rf'[ \t>]*{fence[0]}{{{len(fence)},}}[ \t]*', line):
                fence = None
            out.append('')
            continue
        fence = None
        if not comment:
            opened = FENCE.match(line)
            if opened:
                flush()
                fence, quoted = opened.group(2), '>' in opened.group(1)
                out.append('')
                continue
            starts = COMMENT.match(line)
            if starts or BLOCK_START.match(line) or not line.strip(' \t>'):
                flush()
            comment = bool(starts)
            closed = line.find('-->', starts.end() - 2) if starts else -1
        else:
            closed = line.find('-->')
        if comment:
            if closed < 0:
                out.append('')
                continue
            comment = False
            line = blank(line[:closed + 3]) + line[closed + 3:]
        block.append(line)
        if re.match(r'[ \t>]*#{1,6}(?:[ \t]|$)', line):
            flush()  # a heading is one line
    flush()
    return '\n'.join(out)


def guidance_links(path):
    """Yield (line number, target as written) for each relative Markdown link a reader can follow."""
    try:
        text = path.read_text(encoding='utf-8')
    except (OSError, UnicodeDecodeError):
        return
    for n, line in enumerate(visible_text(text).split('\n'), 1):
        for m in LINK.finditer(line):
            target = raw_path(m.group(1))
            if target and not re.match(r'[a-z][a-z0-9+.-]*:', target, re.I) and not PLACEHOLDER.search(target):
                yield n, target


def check_routes(root, entry='AGENTS.md', skip=SKIP, fixtures=FIXTURES):
    """Walk guidance links from the entry; report declared guidance nothing reaches and routed links that do not resolve."""
    is_guidance = lambda rel: rel.name.lower() in GUIDANCE and not set(rel.parts[:-1]) & set(fixtures)  # noqa: E731
    declared = {p.relative_to(root) for p in files_under(root, skip) if is_guidance(p.relative_to(root))}
    start = Path(entry)
    if not (root / start).is_file():
        return [Finding('ERROR', 'route-entry', entry, 'the canonical entry does not exist.',
                        'pass the entry with --routes PATH, relative to the root.')]
    findings, seen, queue = [], {start}, [start]
    left_out = partition(root, skip)[1]
    while queue:
        rel = queue.pop(0)
        for n, target in guidance_links(root / rel):
            dest = Path(os.path.normpath(root / rel.parent / unquote(target)))
            if not dest.exists():
                findings.append(Finding('ERROR', 'broken-route', f'{rel.as_posix()}:{n}', f'route to {target} does not resolve.',
                                        'point it at the file\'s present path, or remove the route.'))
                continue
            try:
                dest_rel = dest.relative_to(root)
            except ValueError:
                continue  # outside the root: an endpoint
            if dest.is_file() and is_guidance(dest_rel) and dest_rel not in seen and dest not in left_out:
                seen.add(dest_rel)
                queue.append(dest_rel)
    for rel in sorted(declared - seen):
        parent = next((a for a in rel.parents if any(s.parent == a for s in seen)), None)
        via = next(s for s in sorted(seen) if s.parent == parent).as_posix() if parent is not None else start.as_posix()
        findings.append(Finding('ERROR', 'unreachable', rel.as_posix(), f'no route from {start.as_posix()} reaches it.',
                                f'link {rel.as_posix()} from a routed guidance file such as {via}, or remove it; '
                                'a link from a README or another non-guidance file is not a route.'))
    return findings


PAGES = {'.md': 'markdown', '.markdown': 'markdown', '.html': 'html', '.htm': 'html'}
RUNTIME_META = 'check-links:runtime-anchors'
CODE_SPAN = re.compile(r'(`+).+?\1')
ATX = re.compile(r'^ {0,3}#{1,6}(?:[ \t]+(.*?))?(?:[ \t]+#+)?[ \t]*$')
SETEXT = re.compile(r'^ {0,3}(?:=+|-+)[ \t]*$')
INLINE_ANCHOR = re.compile(r'<[a-zA-Z][^>]*?\s(?:id|name)\s*=\s*["\']([^"\']+)["\']')
Page = namedtuple('Page', 'anchors ids scripts runtime hrefs')


class _Html(HTMLParser):
    """Static markup only: script bodies are data, never run, and name no element."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids, self.names, self.hrefs, self.scripts, self.runtime = {}, set(), [], False, None

    def handle_starttag(self, tag, attrs):
        a, line = dict(attrs), self.getpos()[0]
        if tag == 'script':
            self.scripts = True
        if a.get('id'):
            self.ids.setdefault(a['id'], []).append(line)
        if tag == 'a' and a.get('name'):
            self.names.add(a['name'])
        if tag in ('a', 'area') and a.get('href'):
            self.hrefs.append((line, a['href']))
        if tag == 'meta' and a.get('name') == RUNTIME_META and a.get('content'):
            self.runtime = a['content']


def slug(text):
    """GitHub-style heading slug; see the --fragments rules in the module docstring."""
    text = re.sub(r'!?\[([^\]]*)\]\([^)]*\)', r'\1', text)
    text = re.sub(r'<[^>]+>', '', text).strip().lower()
    return re.sub(r'[^\w\- ]', '', text).replace(' ', '-')


def markdown_lines(text):
    """Yield (line number, line) outside code fences."""
    fenced = False
    for n, line in enumerate(text.split('\n'), 1):
        if line.lstrip().startswith('```'):
            fenced = not fenced
            continue
        if not fenced:
            yield n, line


def markdown_anchors(text):
    anchors, occurrences, prev = set(), {}, ''
    for _, line in markdown_lines(text):
        m = ATX.match(line)
        heading = (m.group(1) or '') if m else (prev if prev.strip() and SETEXT.match(line) and not ATX.match(prev) else None)
        if heading is not None:
            base = result = slug(heading)
            while result in occurrences:  # github-slugger: a repeat gets -1, -2, ...
                occurrences[base] += 1
                result = f'{base}-{occurrences[base]}'
            occurrences[result] = 0
            anchors.add(result)
        anchors.update(INLINE_ANCHOR.findall(CODE_SPAN.sub('', line)))
        prev = '' if heading is not None else line
    return anchors


def read_page(path, kind):
    text = path.read_text(encoding='utf-8', errors='replace')
    if kind == 'markdown':
        return Page(markdown_anchors(text), {}, False, None, [])
    parser = _Html()
    parser.feed(text)
    parser.close()
    return Page(set(parser.ids) | parser.names | {'top'}, parser.ids, parser.scripts, parser.runtime, parser.hrefs)


def check_fragments(root, skip=SKIP):
    """Check each local link's #fragment against the static anchors of its Markdown or HTML target."""
    findings, pages = [], {}

    def page(p):
        if p not in pages:
            pages[p] = read_page(p, PAGES[p.suffix.lower()])
        return pages[p]

    for f in files_under(root, skip):
        rel, kind = f.relative_to(root), PAGES.get(f.suffix.lower())
        if kind is None or rel.parts[0] in EXAMPLES:
            continue
        if kind == 'markdown':
            text = f.read_text(encoding='utf-8', errors='replace')
            links = [(n, m.group(1)) for n, line in markdown_lines(text) for m in LINK.finditer(CODE_SPAN.sub('', line))]
        else:
            links = page(f).hrefs
            for anchor, lines in sorted(page(f).ids.items()):
                if len(lines) > 1:
                    findings.append(Finding('ERROR', 'duplicate-id', f'{rel}:{lines[1]}',
                                            f'id "{anchor}" is defined {len(lines)} times (lines {", ".join(map(str, lines))}): '
                                            f'a link to #{anchor} is ambiguous.', 'give each element its own id.'))
        for n, raw in links:
            if '#' not in raw or re.match(r'[a-z][a-z0-9+.-]*:', raw, re.I) or PLACEHOLDER.search(raw):
                continue
            path, frag = raw_path(raw), raw.split('#', 1)[1]
            if not frag:
                continue
            where, shown = f'{rel}:{n}', f'{path or rel.name}#{frag}'
            dest = f if not path else Path(os.path.normpath(f.parent / unquote(path)))
            if not dest.exists():
                if kind == 'html':  # a Markdown link to a missing file is already a broken-link
                    findings.append(Finding('ERROR', 'broken-fragment', where, f'link to {shown}: {path} does not exist.',
                                            'point it at the file\'s present path, or remove the link.'))
                continue
            target = os.path.relpath(dest, root)
            if not dest.is_file() or dest.suffix.lower() not in PAGES or frag.startswith(':~:'):
                findings.append(Finding('WARNING', 'unverified-fragment', where,
                                        f'link to {shown}: fragments are checked only in Markdown and HTML targets, and text fragments (#:~:) not at all.',
                                        'link the file without a fragment, or check the destination by hand.'))
                continue
            pg = page(dest)
            if frag in pg.anchors or unquote(frag) in pg.anchors:
                continue
            if pg.runtime:
                check_file = next((c for c in (dest.parent / pg.runtime, root / pg.runtime) if c.is_file()), None)
                if check_file is not None:
                    check_rel = os.path.relpath(check_file, root)
                    findings.append(Finding('NOTE', 'runtime-fragment', where,
                                            f'link to {shown}: {target} has no static anchor "{frag}"; the page declares '
                                            f'the runtime check {check_rel} for its dynamic anchors, which was not run here.',
                                            f'run {check_rel} separately to settle it.'))
                else:
                    findings.append(Finding('WARNING', 'unverified-fragment', where,
                                            f'link to {shown}: the runtime check {pg.runtime} that {target} declares names no file '
                                            'beside the page or under the root.',
                                            f'point the {RUNTIME_META} meta at the check\'s file, not a directory.'))
            elif pg.scripts:
                findings.append(Finding('WARNING', 'unverified-fragment', where,
                                        f'link to {shown}: {target} has no static anchor "{frag}" and runs scripts that may create it.',
                                        f'give the element a static id, or declare a runtime check with '
                                        f'<meta name="{RUNTIME_META}" content="PATH">.'))
            else:
                findings.append(Finding('ERROR', 'broken-fragment', where,
                                        f'link to {shown}: {target} has no id or heading "{frag}".',
                                        'point the fragment at the section\'s present id or heading slug, or drop it.'))
    return findings


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--root', default='.')
    ap.add_argument('--skip', default=','.join(SKIP))
    ap.add_argument('--orphans', default=None)
    ap.add_argument('--also', default='')
    ap.add_argument('--routes', nargs='?', const='AGENTS.md', default=None, metavar='ENTRY')
    ap.add_argument('--fragments', action='store_true')
    ap.add_argument('--strict', action='store_true')
    args = ap.parse_args(argv)
    root = Path(args.root)
    if not root.is_dir():
        print(f'ERROR read {root}: not a directory. Fix: pass the corpus root with --root.')
        return 2
    root, skip = root.resolve(), tuple(x for x in args.skip.split(',') if x)
    findings = check(root, skip, None if args.orphans is None else [x for x in args.orphans.split(',') if x],
                     tuple(x for x in args.also.split(',') if x))
    if args.routes is not None:
        findings += check_routes(root, args.routes, skip)
    if args.fragments:
        findings += check_fragments(root, skip)
    left_out = len(partition(root, skip)[1])
    for f in findings:
        print(f.line())
    errors = sum(f.severity == 'ERROR' for f in findings)
    warnings = sum(f.severity == 'WARNING' for f in findings)
    notes = len(findings) - errors - warnings
    print(f'check_links: {errors} error(s), {warnings} warning(s)' + (f', {notes} note(s)' if notes else '')
          + (f'; {left_out} file(s) left out because Git ignores them' if left_out else ''))
    return 1 if errors or (args.strict and warnings) else 0


if __name__ == '__main__':
    sys.exit(main())
