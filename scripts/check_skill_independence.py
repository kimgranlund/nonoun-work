#!/usr/bin/env python3
"""Does each skill do its whole job from its own folder? (T-1289; the rule: docs/references/maintainer-guide.md)

Usage:
  check_skill_independence.py [--root <repo>] [--list <json>]
      The static part: read every plugins/<plugin>/skills/<skill>/ and print each reference that leaves the skill's
      unit as `<skill>: <file>:<line>: <kind>: <target>`. Kinds:
        link    a relative Markdown or HTML link (not in a code fence, code span or comment)
        import  a module specifier, a sourced shell file, a CSS @import, or a Python module path, also when code builds
                the path in the import or in variables of the same file
        path    a ${CLAUDE_PLUGIN_ROOT} or ${CLAUDE_SKILL_DIR} path, also in a fence, because a fence holds commands
        cache   a path into a versioned plugin cache folder, also in a fence
      Exit 0 when the findings equal the known list, 1 on a new finding, on a listed one that is gone, or on a bad
      list. Two uses are counted and never fail: a skill's use of its own plugin outside skills/ (scripts/, agents/),
      and a code line that builds a path into a peer and does not import it (whether the skill copes without the peer is what --run shows).
  check_skill_independence.py --run <skill> [--timeout <seconds per command>]
      Copy that one skill into an empty temporary folder, run its own checks in place and there, and compare exit code
      and output. <skill> is a folder name or <plugin>/<skill>. Its own checks are, together: its rows in the CHECKS
      table of scripts/check-design.sh, its commands under "checks" in the list file, its tests (tests/test_*.py,
      scripts/test_*.py, *.test.mjs) and scripts/check.mjs. HOME is an empty folder in both runs, so a personal copy
      of a peer cannot stand in for it.
      Exit 0 same result, 1 different, 3 not established (no check, a time limit, a missing browser or package, a
      check that fails in place, or tests skipped in both runs).
  check_skill_independence.py selftest

The list file (default scripts/skill-independence.json) holds:
  units   the exceptions: {"plugin": P} or {"name": N, "skills": ["P/a", "P/b"]}, each with a "reason". Skills of one
          unit may use each other; a path into another plugin or a cache folder still fails.
  known   today's failures, one line each, `<skill>: <file>: <kind>: <target>`, without the line number so that an edit
          above one does not break the gate. Two equal references are two lines. The list only shrinks.
  checks  {"P/skill": [command, ...]}: a skill's own checks that --run cannot find by name.
"""
import argparse
import bisect
from collections import Counter, namedtuple
import json
import os
from pathlib import Path
import posixpath
import re
import shlex
import shutil
import signal
import site
import subprocess
import sys
import tempfile

LIST = 'scripts/skill-independence.json'
MARKUP = {'.md', '.html'}
SCRIPT = {'.mjs', '.js', '.cjs', '.ts', '.tsx', '.jsx', '.svelte'}
CODE = SCRIPT | {'.py', '.sh', '.css', '.html'}
TEXT = MARKUP | CODE | {'.json', '.yaml', '.yml', '.toml', '.txt'}
SPAN = 2000  # the longest expression read, in characters
SKIP_DIRS = {'node_modules', '__pycache__', '.git'}

MD_LINK = re.compile(r'\]\(\s*<?([^)\s>]+)')
MD_REF = re.compile(r'^\s{0,3}\[[^\]]+\]:\s*<?([^\s>]+)', re.M)
HTML_LINK = re.compile(r'\b(?:href|src)\s*=\s*["\']([^"\']+)["\']')
JS_IMPORT = re.compile(r'''(?:\bfrom|\bimport|\b(?:import|require)\s*\()\s*(["'`])(\.\.?/[^"'`]+)\1''')
CSS_IMPORT = re.compile(r'''@import\s+(?:url\(\s*)?["']?([^"')\s;]+)''')
SH_SOURCE = re.compile(r'(?:^|[;&|]\s*)(?:source|\.)\s+[^\n;]*?((?:\.\./)+[^\s"\';]+)', re.M)
# An import whose path is an expression: read the argument, and the variables in it (built_imports).
JS_LOAD = re.compile(r'\b(?:import|require)\s*\(')
PY_LOAD = re.compile(r'\bsys\.path\.(?:insert|append|extend)\s*\(|\b(?:spec_from_file_location|run_path|import_module)\s*\('
                     r'|\bsys\.path(?:\[[^\]\n]*\])?\s*\+?=(?!=)')
SH_LOAD = re.compile(r'(?:^|[;&|]\s*)(?:source|\.)[ \t]+', re.M)
ASSIGN = re.compile(r'(?<![\w$.])([A-Za-z_$][\w$]*)\s*(?::[^=\n(){}]{1,80})?=(?![=>])')
ROOT_PATH = re.compile(r'\$\{?[A-Z_]*(PLUGIN_ROOT|SKILL_DIR)\}?["\']?/([^\s"\'`)\]>,;]+)')
# A path into a peer that code builds: the skill's name, then one of its own top-level entries, as one string or as
# join() arguments. A list of skill names or a bare mention is not a path.
PEER_PATH = re.compile(r'''(?<![\w-])(?=([a-z][a-z0-9-]*)(?:/|["'`]\s*[,/]\s*["'`])([\w-][\w.-]*))'''
                       r'''|(?<=/skills/)([a-z][a-z0-9-]*)(?=["'`])''')
# A path that ends at a peer's folder, with the rest joined on elsewhere.
PEER_FOLDER = re.compile(r'''(?:\.\./|[/,]\s*["'`])([a-z][a-z0-9-]*)(?=["'`])''')
CACHE = re.compile(r'''plugins/cache/(?:[^\s/"'`)]+/)*?(?:v?\d+\.\d+[^\s"'`)]*|<[^>\s]*version[^>\s]*>[^\s"'`)]*|\*[^\s"'`)]*)''')
VERSION = re.compile(r'v?\d+\.\d+(\.\d+)?([-+].*)?$')

Finding = namedtuple('Finding', 'skill file line kind target')


def show(f):
    return f'{f.skill}: {f.file}:{f.line}: {f.kind}: {f.target}'


def key(f):
    return f'{f.skill}: {f.file}: {f.kind}: {f.target}'


def blank(match):
    """The same text length in lines, with nothing in it, so line numbers hold."""
    return '\n' * match.group().count('\n')


def mask_markdown(text):
    """Blank fenced blocks, HTML comments and code spans."""
    out, fence = [], None
    for line in text.split('\n'):
        mark = re.match(r'[ \t>]*(?:(?:[-*+]|\d+[.)])[ \t]+)*(`{3,}|~{3,})(.*)$', line)
        if fence:
            if mark and mark.group(1)[0] == fence[0] and len(mark.group(1)) >= len(fence) and not mark.group(2).strip():
                fence = None
            out.append('')
        elif mark and not (mark.group(1)[0] == '`' and '`' in mark.group(2)):
            fence = mark.group(1)
            out.append('')
        else:
            out.append(line)
    text = re.sub(r'<!--.*?-->', blank, '\n'.join(out), flags=re.S)
    return re.sub(r'(?<!`)(`+)(?!`)([^\n]*?[^`\n])\1(?!`)', '', text)


def expression(text, start, stop=',;\n'):
    """The expression at `start`: to a character of `stop` or a closing bracket, over lines in brackets."""
    depth, quote, i = 0, '', start
    while i < min(len(text), start + SPAN):
        c = text[i]
        if quote:
            i += c == '\\'
            quote = '' if c == quote or (c == '\n' and quote != '`') else quote
        elif c in '"\'`':
            quote = c
        elif c in '([{':
            depth += 1
        elif c in ')]}':
            depth -= 1
            if depth < 0:
                break
        elif depth == 0 and c in stop:
            break
        i += 1
    return text[start:i]


def mask_comments(text, suffix):
    """Blank whole-line comments: prose about a peer is not a use of it."""
    if suffix in ('.py', '.sh'):
        return re.sub(r'^[ \t]*#.*$', '', text, flags=re.M)
    text = re.sub(r'<!--.*?-->', blank, text, flags=re.S) if suffix in ('.html', '.svelte') else text
    text = re.sub(r'^[ \t]*/\*.*?\*/', blank, text, flags=re.M | re.S)
    return re.sub(r'^[ \t]*//.*$', '', text, flags=re.M)


class Repo:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.skills = {f'{p.parent.parent.parent.name}/{p.parent.name}': p.parent
                       for p in sorted(self.root.glob('plugins/*/skills/*/SKILL.md'))}
        self.plugins = {p.name for p in (self.root / 'plugins').iterdir() if p.is_dir()}
        self.units = []
        self.by_name = {}
        for name in self.skills:
            self.by_name.setdefault(name.split('/')[1], []).append(name)

    def load(self, path):
        """Read the list file; return (known lines, errors)."""
        data = json.loads(Path(path).read_text(encoding='utf-8'))
        errors = []
        for unit in data.get('units', []):
            name = unit.get('plugin') or unit.get('name')
            members = unit.get('skills')
            if not name or not str(unit.get('reason', '')).strip():
                errors.append(f'unit {name or unit}: needs a plugin, or a name and skills, and a reason')
            elif ('plugin' in unit) == ('skills' in unit):
                errors.append(f'unit {name}: is either a plugin or a named set of skills')
            elif 'plugin' in unit and name not in self.plugins:
                errors.append(f'unit {name}: no such plugin')
            elif members is not None and [m for m in members if m not in self.skills]:
                errors.append(f'unit {name}: no such skill: {", ".join(m for m in members if m not in self.skills)}')
            elif members is not None and len({m.split("/")[0] for m in members}) != 1:
                errors.append(f'unit {name}: its skills must be in one plugin')
            else:
                self.units.append({s for s in self.skills if s.split('/')[0] == name} if 'plugin' in unit
                                  else set(members))
        return data.get('known', []), errors

    def reach(self, home, target):
        """Where a repository path leads for the skill `home`: 'fail', 'own-plugin' or None."""
        parts = target.split('/')
        plugin = home.split('/')[0]
        if len(parts) < 2 or parts[0] != 'plugins' or parts[1] not in self.plugins:
            return None
        if parts[1] != plugin:
            return 'fail'
        if parts[2:3] != ['skills']:
            return 'own-plugin' if parts[2:] and (self.root / target).exists() else None
        peer = f'{plugin}/{parts[3]}' if parts[3:] else None
        if peer not in self.skills or peer == home or any({peer, home} <= u for u in self.units):
            return None
        return 'fail'

    def scan(self):
        """(findings, own-plugin uses, code lines that build a path into a peer)."""
        findings, own, built = [], [], []
        for home, folder in self.skills.items():
            for base, dirs, names in os.walk(folder):
                dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
                for name in sorted(names):
                    path = Path(base, name)
                    if path.suffix in TEXT and not path.is_symlink():
                        self.scan_file(home, path, findings, own, built)
        return findings, own, built

    def scan_file(self, home, path, findings, own, built):
        text = path.read_text(encoding='utf-8', errors='replace')
        rel = path.relative_to(self.root).as_posix()
        here = posixpath.dirname(rel)
        plugin, skill = home.split('/')

        def add(kind, body, at, target, start):
            target = re.split(r'[#?]', target)[0].rstrip('.,:')
            if not target or '://' in target or target.startswith(('/', 'mailto:', 'data:')):
                return
            line = body.count('\n', 0, at) + 1
            parts = target.split('/')
            if '..' in parts and any(VERSION.match(p) for p in parts[:-1]):
                # The cache layout puts a version folder between a plugin and its skills.
                findings.append(Finding(skill, rel, line, 'cache', target))
                return
            full = posixpath.normpath(posixpath.join(start, target))
            where = self.reach(home, full)
            if where:
                (findings if where == 'fail' else own).append(Finding(skill, rel, line, kind, full))

        if 'plugins/cache/' in text:
            for m in CACHE.finditer(text):
                findings.append(Finding(skill, rel, text.count('\n', 0, m.start()) + 1, 'cache', m.group().rstrip('.,:')))
        if 'PLUGIN_ROOT' in text or 'SKILL_DIR' in text:
            for m in ROOT_PATH.finditer(text):
                add('path', text, m.start(), m.group(2),
                    f'plugins/{plugin}' + (f'/skills/{skill}' if m.group(1) == 'SKILL_DIR' else ''))
        if path.suffix in MARKUP and '../' in text:
            body = mask_markdown(text) if path.suffix == '.md' else mask_comments(text, '.html')
            for pattern in (MD_LINK, MD_REF, HTML_LINK) if path.suffix == '.md' else (HTML_LINK,):
                for m in pattern.finditer(body):
                    add('link', body, m.start(), m.group(1), here)
        if path.suffix not in CODE:
            return
        body = mask_comments(text, path.suffix)
        imported = len(findings)
        if '../' in body:
            for pattern, group, kinds in ((JS_IMPORT, 2, SCRIPT | {'.html'}), (CSS_IMPORT, 1, {'.css', '.html', '.svelte'}),
                                          (SH_SOURCE, 1, {'.sh'})):
                if path.suffix in kinds:
                    for m in pattern.finditer(body):
                        add('import', body, m.start(), m.group(group), here)
        if path.suffix not in SCRIPT | {'.py', '.sh'}:
            return
        seen = {f.line for f in findings[imported:]}
        for start, target, defined in self.built_imports(home, body, path.suffix):
            line = body.count('\n', 0, start) + 1
            if line not in seen:
                findings.append(Finding(skill, rel, line, 'import', target))
            seen |= {line} | {body.count('\n', 0, d) + 1 for d in defined}
        for start, target in self.peer_paths(home, body):
            line = body.count('\n', 0, start) + 1
            if line not in seen:
                seen.add(line)
                built.append(Finding(skill, rel, line, 'code', target))

    def peer(self, home, name, entry=''):
        """The repository path of a peer skill's folder or entry, None when it is no peer or one of the same unit."""
        full = self.by_name.get(name, ())
        if not full or home in full:
            return None
        full = ([s for s in full if s.split('/')[0] == home.split('/')[0]] or full)[0]
        if not (self.skills[full] / entry).exists() or any({home, full} <= u for u in self.units):
            return None
        return f'plugins/{full.split("/")[0]}/skills/{name}/{entry}'.rstrip('/')

    def peer_paths(self, home, code):
        for m in PEER_PATH.finditer(code):
            target = self.peer(home, m.group(1) or m.group(3), m.group(2) or '')
            if target:
                yield m.start(), target

    def built_imports(self, home, body, suffix):
        """[(offset, target, offsets of the variables it came through)]: imports whose path code builds, in the
        import itself or through variables of the same file."""
        load = JS_LOAD if suffix in SCRIPT else PY_LOAD if suffix == '.py' else SH_LOAD
        loads = [(m.start(), m.end()) for m in load.finditer(body)]
        # Follow each peer path outward: into an import, or into a variable and then to each use of that variable.
        todo = [(at, target, frozenset()) for at, target in self.peer_paths(home, body)] if loads else []
        todo += [(m.start(1), self.peer(home, m.group(1)), frozenset()) for m in PEER_FOLDER.finditer(body) if loads]
        todo = sorted((t for t in todo if t[1]), key=lambda t: t[0])
        if not todo:
            return []
        assigned = [(m.end(), m.start(), m.group(1)) for m in ASSIGN.finditer(body)]
        # A variable's name in a plain string is text; `${NAME}`, f-strings and shell words are uses.
        code = body if suffix == '.sh' else re.sub(r"""(?<![fF])(["'])(?:\\.|(?!\1)[^\\\n])*\1""", lambda m: ' ' * len(m.group()), body)
        found, known = {}, set()
        while todo:
            at, target, through = todo.pop(0)
            for start, end in loads:
                if end <= at <= end + len(expression(body, end, '' if body[end - 1] == '(' else ';\n')):
                    found.setdefault(start, (target, through))
            first = bisect.bisect_left(assigned, (at - SPAN,))
            for end, start, name in assigned[first:bisect.bisect_right(assigned, (at + 1,))]:
                # A path inside a function's body is a step of it, not its value.
                if (name not in known and at <= end + len(expression(body, end))
                        and not re.search(r'=>\s*\{|\bfunction\b', body[end:at])):
                    known.add(name)
                    todo += [(m.start(), target, through | {start})
                             for m in re.finditer(rf'(?<![\w.]){re.escape(name)}(?!\w)', code) if m.start() != start]
        return [(start, *found[start]) for start in sorted(found)]


def compare(findings, known):
    """Messages for each finding the list does not hold and each listed line with no finding."""
    left, messages = Counter(known), []
    for f in findings:
        if left[key(f)] > 0:
            left[key(f)] -= 1
        else:
            messages.append(f'new: {show(f)}')
    for line, count in left.items():
        messages += [f'gone: {line}: delete its line from {LIST}'] * count
    return messages


def check(root, list_file=None):
    """The static part for another gate (check-packaging.py): the error messages, empty when it passes."""
    repo = Repo(root)
    known, errors = repo.load(list_file or Path(root) / LIST)
    return [f'skill independence: {m}' for m in errors + compare(repo.scan()[0], known)]


def static(root, list_file):
    repo = Repo(root)
    known, errors = repo.load(list_file)
    findings, own, built = repo.scan()
    for f in findings:
        print(show(f))
    messages = errors + compare(findings, known)
    print(f'{len(repo.skills)} skills, {len(findings)} references leave {len({(f.file.split("/")[1], f.skill) for f in findings})} '
          f'of them, {len(known)} known')
    print(f'not failed: {len(own)} uses of the own plugin outside skills/ in {len({f.skill for f in own})} skills; '
          f'{len(built)} code lines build a path into a peer in {len({f.skill for f in built})} skills (judge with --run): '
          f'{", ".join(sorted({f.skill for f in built})) or "none"}')
    for m in messages:
        print('FAIL:', m, file=sys.stderr)
    print('FAIL' if messages else 'PASS')
    return 1 if messages else 0


# --run -----------------------------------------------------------------------------------------------------------

NEEDS = re.compile(r"playwright|chromium|browser|\bchrome\b|Cannot find (?:package|module) '[^./]|No module named", re.I)
SKIPPED = re.compile(r'^\s*skip(?:ped)?\b(?! 0$).*$|^(?:\W|\u2139)*skipped [1-9]\d*$|skipped=[1-9]\d*', re.M | re.I)
Run = namedtuple('Run', 'rc text')  # rc None: the time limit


def own_checks(repo, home, data):
    """[(folder inside the skill, argv)]: the skill's own checks; sources in the module docstring."""
    plugin, skill = home.split('/')
    folder, rows = repo.skills[home], []
    gate = repo.root / 'scripts/check-design.sh'
    if plugin == 'design' and gate.is_file():
        table = re.search(r"^CHECKS='(.*?)'$", gate.read_text(encoding='utf-8'), re.M | re.S)
        rows += [(d, shlex.split(c)) for s, d, c in (r.split('|', 2) for r in table.group(1).split('\n')) if s == skill]
    rows += [('.', shlex.split(c)) for c in data.get('checks', {}).get(home, [])]
    if list(folder.glob('tests/test_*.py')):
        rows.append(('.', ['python3', '-B', '-m', 'unittest', 'discover', '-s', 'tests']))
    rows += [('.', ['python3', '-B', f'scripts/{p.name}']) for p in sorted(folder.glob('scripts/test_*.py'))]
    if not any('--test' in argv for _, argv in rows) and [p for p in folder.rglob('*.test.mjs') if 'node_modules' not in p.parts]:
        rows.append(('.', ['node', '--test']))
    if (folder / 'scripts/check.mjs').is_file() and not any('scripts/check.mjs' in argv for _, argv in rows):
        rows.append(('.', ['node', 'scripts/check.mjs']))
    return rows


def execute(argv, cwd, env, limit):
    try:
        p = subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, text=True, errors='replace', start_new_session=True)
    except OSError as exc:
        return Run(127, f'{argv[0]}: {exc.strerror}')
    try:
        text, _ = p.communicate(timeout=limit)
        return Run(p.returncode, text)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(p.pid, signal.SIGKILL)  # only the group this call started
        except ProcessLookupError:
            pass
        except PermissionError:
            if p.poll() is None:
                raise
        p.communicate()
        return Run(None, '')


def normal(text, folder):
    """The output lines without what differs between any two runs: the folder, temporary paths, times, order."""
    for path in {str(folder), os.path.realpath(folder)}:
        text = text.replace(path, '<skill>')
    text = re.sub(r'(?:/private)?/(?:tmp|var/folders)/[^\s\'"):,]+', '<tmp>', text)
    text = re.sub(r'\d+(?:\.\d+)?\s*(?:ms|s|seconds)\b|(duration_ms:?) [\d.]+', '<time>', text)
    return Counter(line.strip() for line in text.split('\n') if line.strip())


def judge(place, alone, folder, copy, again):
    """(verdict, reason) for one command; `again` reruns it in place."""
    if place.rc is None or alone.rc is None:
        return 'not established', 'time limit ' + ('in place' if place.rc is None else 'alone')
    if place.rc != 0:
        if alone.rc == 0:
            return 'different', f'exit {place.rc} in place, exit 0 alone'
        need = next((l.strip() for l in place.text.split('\n') if NEEDS.search(l)), None)
        return 'not established', f'exit {place.rc} in place' + (f', it needs: {need[:160]}' if need else '')
    if alone.rc != 0:
        lines = [l.strip() for l in alone.text.split('\n') if l.strip()]
        why = next((l for l in lines if re.search(r'Error|FAIL|not ok|✖', l)), lines[-1] if lines else 'no output')
        return 'different', f'exit 0 in place, exit {alone.rc} alone: {why.replace(str(copy), "<skill>")[:200]}'
    a, b = normal(place.text, folder), normal(alone.text, copy)
    if a != b:
        second = again()
        c = normal(second.text, folder)
        if second.rc != 0 or c != a:
            return 'not established', 'its output changes between two runs in place'
        line = next(iter((b - a) or (a - b)))
        return 'different', f'exit 0 both, but the output {"alone has" if b - a else "in place also has"}: {line[:200]}'
    skip = SKIPPED.search(place.text)
    if skip:
        return 'not established', f'exit 0 both, but skipped in both: {skip.group().strip()[:160]}'
    return 'same', 'exit 0 both, same output'


def run_skill(root, list_file, name, limit, out=print):
    repo = Repo(root)
    data = json.loads(Path(list_file).read_text(encoding='utf-8'))
    homes = [s for s in repo.skills if name in (s, s.split('/')[1])]
    if len(homes) != 1:
        out(f'--run {name}: ' + (f'name one of {", ".join(homes)}' if homes else 'no such skill'))
        return 2
    home, folder = homes[0], repo.skills[homes[0]]
    rows = own_checks(repo, home, data)
    if not rows:
        out(f'{home}: NOT ESTABLISHED: it has no check of its own')
        return 3
    verdicts = []
    with tempfile.TemporaryDirectory(prefix='skill-alone-') as tmp:
        tmp = os.path.realpath(tmp)
        user, copy = Path(tmp, 'home'), Path(tmp, 'alone', folder.name)
        user.mkdir()
        shutil.copytree(folder, copy, symlinks=True, ignore=shutil.ignore_patterns('__pycache__'))
        env = {k: v for k, v in os.environ.items()
               if k not in ('SKILLS_DIR', 'AGENT_CONTRACTS') and not k.endswith('PLUGIN_ROOT')}
        config = Path.home() / '.gitconfig'
        env.update(HOME=str(user), PYTHONDONTWRITEBYTECODE='1', PYTHONUSERBASE=site.getuserbase())
        if config.is_file():
            env.setdefault('GIT_CONFIG_GLOBAL', str(config))
        for sub, argv in rows:
            place = execute(argv, folder / sub, env, limit)
            alone = execute(argv, copy / sub, env, limit) if place.rc is not None else Run(None, '')
            verdict, why = judge(place, alone, folder, copy, lambda: execute(argv, folder / sub, env, limit))
            verdicts.append(verdict)
            out(f'{home}: {verdict.upper()}: {"" if sub == "." else f"({sub}) "}{" ".join(argv)}: {why}')
    code = 1 if 'different' in verdicts else 3 if 'not established' in verdicts else 0
    out(f'{home}: {({0: "SAME", 1: "DIFFERENT", 3: "NOT ESTABLISHED"})[code]}: '
        + ', '.join(f'{n} {v}' for v, n in Counter(verdicts).items()))
    return code


# selftest --------------------------------------------------------------------------------------------------------

def selftest():
    misses = []

    def expect(name, ok, got=None):
        print(f'ok: {name}' if ok else f'FAIL: {name} (got {got})')
        if not ok:
            misses.append(name)

    with tempfile.TemporaryDirectory(prefix='skill-independence-') as tmp:
        root, lst = Path(tmp).resolve(), Path(tmp).resolve() / 'list.json'

        def put(rel, text):
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding='utf-8')

        def rules(**data):
            lst.write_text(json.dumps(data), encoding='utf-8')

        def shown():
            repo = Repo(root)
            repo.load(lst)
            return [show(f) for f in repo.scan()[0]]

        for s in ('p/one', 'p/two', 'p/three', 'q/far', 'sdlc/a', 'sdlc/b'):
            plugin, skill = s.split('/')
            put(f'plugins/{plugin}/skills/{skill}/SKILL.md', f'---\nname: {skill}\n---\n')
            put(f'plugins/{plugin}/skills/{skill}/scripts/lib.mjs', 'export const x = 1\n')
        put('plugins/p/scripts/tool.py', '')
        rules()
        expect('a clean tree has no finding', shown() == [] and check(root, lst) == [], shown())

        one = 'plugins/p/skills/one/'
        cases = [
            ('a peer link', 'ref.md', 'a\n\nSee [two](../two/SKILL.md#x).\n', ['3: link: plugins/p/skills/two/SKILL.md']),
            ('a reference-style peer link', 'ref.md', '[t]: ../two/SKILL.md\n', ['1: link: plugins/p/skills/two/SKILL.md']),
            ('an HTML peer link', 'a.html', '<p>\n<a href="../two/a.html">x</a>', ['2: link: plugins/p/skills/two/a.html']),
            ('a link into another plugin', 'ref.md', '[f](../../../q/skills/far/SKILL.md)', ['1: link: plugins/q/skills/far/SKILL.md']),
            ('a line after a fence keeps its number', 'ref.md', '```\n[x](../two/no.md)\n```\n[two](../two/SKILL.md)\n',
             ['4: link: plugins/p/skills/two/SKILL.md']),
            ('a peer import', 'scripts/m.mjs', "\nimport { x } from '../../two/scripts/lib.mjs'\n",
             ['2: import: plugins/p/skills/two/scripts/lib.mjs']),
            ('a peer side-effect import', 'scripts/m.mjs', "import '../../two/scripts/lib.mjs'", ['1: import: plugins/p/skills/two/scripts/lib.mjs']),
            ('a peer re-export', 'scripts/m.mjs', "export * from '../../two/scripts/lib.mjs'", ['1: import: plugins/p/skills/two/scripts/lib.mjs']),
            ('a dynamic peer import', 'scripts/m.mjs', "await import('../../two/scripts/lib.mjs')", ['1: import: plugins/p/skills/two/scripts/lib.mjs']),
            ('a peer require', 'scripts/m.cjs', "require('../../two/scripts/lib.mjs')", ['1: import: plugins/p/skills/two/scripts/lib.mjs']),
            ('a Python peer import', 'scripts/m.py', "import sys\nsys.path.insert(0, str(ROOT.parent / 'two' / 'scripts'))\n",
             ['2: import: plugins/p/skills/two/scripts']),
            ('a JS import through a variable', 'scripts/m.mjs',
             "const ROOT = resolve(here, '..'), LIB = resolve(ROOT, '../two/scripts');\nconst { x } = await import(pathToFileURL(join(LIB, 'lib.mjs')));\n",
             ['2: import: plugins/p/skills/two/scripts']),
            ('a JS import through two variables', 'scripts/m.mjs',
             "const PEER = join(SKILLS, 'two')\nconst LIB = `${PEER}/scripts/lib.mjs`\nawait import(LIB)\n", ['3: import: plugins/p/skills/two']),
            ('a JS import that joins the peer path', 'scripts/m.mjs', "\nawait import(join(SKILLS, 'two', 'scripts', 'lib.mjs'))",
             ['2: import: plugins/p/skills/two/scripts']),
            ('a Python import through a variable', 'scripts/m.py',
             "DIR = ROOT.parent / 'two' / 'scripts'\nsys.path.insert(0, str(DIR))\n", ['2: import: plugins/p/skills/two/scripts']),
            ('a Python import from a joined peer folder', 'scripts/m.py',
             "DIR = ROOT.parent / 'two'\nsys.path.insert(\n    0, str(DIR / 'scripts'))\n", ['2: import: plugins/p/skills/two']),
            ('a shell source through a variable', 'scripts/m.sh', 'lib="$here/../../two/scripts"\n. "$lib/lib.sh"\n',
             ['2: import: plugins/p/skills/two/scripts']),
            ('a peer path that is run, not imported', 'scripts/m.mjs',
             "const LIB = resolve(ROOT, '../two/scripts/lib.mjs')\nspawnSync(node, [LIB])\nawait import(join(ROOT, 'LIB', 'x.mjs'))\n", []),
            ('an import of an own copy that a function made beside a peer', 'scripts/m.mjs',
             "const copy = (to) => {\n  cp(join(SKILLS, 'two', 'scripts'), to)\n  return to\n}\nconst dir = copy(tmp)\nawait import(join(dir, 'x.mjs'))\n", []),
            ('an import of its own file through a variable', 'scripts/m.py', "DIR = ROOT / 'scripts'\nsys.path.insert(0, str(DIR))\n", []),
            ('a sourced peer file', 'scripts/m.sh', '. "$(dirname "$0")/../../two/scripts/lib.sh"\n', ['1: import: plugins/p/skills/two/scripts/lib.sh']),
            ('a peer plugin-root path', 'ref.md', 'x\nRead `${CLAUDE_PLUGIN_ROOT}/skills/two/SKILL.md`.', ['2: path: plugins/p/skills/two/SKILL.md']),
            ('a peer plugin-root path in a fence', 'ref.md', '```bash\ncat "${CLAUDE_PLUGIN_ROOT}/skills/two/SKILL.md"\n```\n',
             ['2: path: plugins/p/skills/two/SKILL.md']),
            ('a plugin-root path into another plugin', 'ref.md', '$CLAUDE_PLUGIN_ROOT/../q/scripts/x.py', ['1: path: plugins/q/scripts/x.py']),
            ('a skill-folder path to a peer', 'ref.md', 'x\nRead ${CLAUDE_SKILL_DIR}/../two/SKILL.md', ['2: path: plugins/p/skills/two/SKILL.md']),
            ('its own skill-folder path', 'ref.md', '${CLAUDE_SKILL_DIR}/scripts/lib.mjs', []),
            ('a cache path with * as the version', 'ref.md', 'ls ~/.claude/plugins/cache/shop/p/*/skills',
             ['1: cache: plugins/cache/shop/p/*/skills']),
            ('a cache path', 'ref.md', 'cat ~/.claude/plugins/cache/shop/p/1.2.3/skills/two/SKILL.md', ['1: cache: plugins/cache/shop/p/1.2.3/skills/two/SKILL.md']),
            ('a relative link through a version folder', 'ref.md', '[t](../../../q/1.2.3/skills/far/SKILL.md)', ['1: cache: ../../../q/1.2.3/skills/far/SKILL.md']),
            ('a link inside the skill', 'refs/ref.md', '[s](../SKILL.md) [m](../../one/scripts/lib.mjs)', []),
            ('a web link', 'ref.md', '[w](https://example.com/../two/SKILL.md)', []),
            ('a link in a fenced example', 'ref.md', '~~~md\n```\n[two](../two/SKILL.md)\n~~~\n', []),
            ('a link in a code span', 'ref.md', 'write `[two](../two/SKILL.md)` never', []),
            ('a commented import', 'scripts/m.mjs', "// import '../../two/scripts/lib.mjs'\n", []),
            ('an import inside the skill', 'scripts/m.mjs', "import './lib.mjs'\n", []),
            ('its own plugin-root path', 'ref.md', '${CLAUDE_PLUGIN_ROOT}/skills/one/SKILL.md', []),
            ('a peer named without a path', 'ref.md', 'use `two` if it is installed', []),
        ]
        for name, rel, text, want in cases:
            put(one + rel, text)
            got = shown()
            expect(f'{name}: {"found" if want else "not a finding"}', got == [f'one: {one}{rel}:{w}' for w in want], got)
            expect(f'{name}: {"exits 1" if want else "passes"}', bool(check(root, lst)) == bool(want))
            (root / one / rel).unlink()

        # Counted, never failed: the own plugin's scripts/, and a path code builds.
        put(one + 'ref.md', '${CLAUDE_PLUGIN_ROOT}/scripts/tool.py')
        put(one + 'scripts/m.mjs', "const p = join(SKILLS, 'two', 'scripts', 'lib.mjs')")
        findings, own, built = Repo(root).scan()
        expect('own plugin scripts and a built peer path are counted, not failed', findings == [] and len(own) == 1
               and [f.target for f in built] == ['plugins/p/skills/two/scripts'], (findings, own, built))
        (root / one / 'scripts/m.mjs').unlink()

        # The known list: equal findings need equal lines, and the list only shrinks.
        put(one + 'ref.md', '\n[t](../two/SKILL.md)\n')
        line = f'one: {one}ref.md: link: plugins/p/skills/two/SKILL.md'
        rules(known=[line])
        expect('a listed failure passes', check(root, lst) == [], check(root, lst))
        put(one + 'ref.md', '\n\n\n[t](../two/SKILL.md)\n')
        expect('a listed failure that moves in its file passes', check(root, lst) == [], check(root, lst))
        put(one + 'ref.md', '[t](../two/SKILL.md)\n[t](../two/SKILL.md)\n')
        expect('a second equal reference is new', len(check(root, lst)) == 1 and 'new: one:' in check(root, lst)[0], check(root, lst))
        put(one + 'ref.md', 'fixed\n')
        got = check(root, lst)
        expect('a listed failure that is gone fails and says to delete its line', len(got) == 1 and 'gone: ' + line in got[0]
               and 'delete its line' in got[0], got)

        # Units.
        put('plugins/sdlc/skills/a/ref.md', '[b](../b/SKILL.md) ${CLAUDE_PLUGIN_ROOT}/skills/b/SKILL.md')
        unit = {'plugin': 'sdlc', 'reason': 'one pipeline'}
        rules()
        expect('without its unit an sdlc peer fails', len(check(root, lst)) == 2, check(root, lst))
        rules(units=[unit])
        expect('inside a plugin unit a peer passes', check(root, lst) == [], check(root, lst))
        put('plugins/sdlc/skills/a/ref.md', '[f](../../../q/skills/far/SKILL.md)')
        got = check(root, lst)
        expect('a path from the sdlc unit into another plugin fails', len(got) == 1 and 'link: plugins/q/' in got[0], got)
        (root / 'plugins/sdlc/skills/a/ref.md').unlink()
        put(one + 'ref.md', '[t](../two/SKILL.md)')
        group = {'name': 'pair', 'skills': ['p/one', 'p/two'], 'reason': 'one procedure'}
        rules(units=[group])
        expect('inside a named set of skills a peer passes', check(root, lst) == [], check(root, lst))
        put(one + 'ref.md', '[t](../three/SKILL.md)')
        expect('from the set to a skill outside it fails', len(check(root, lst)) == 1, check(root, lst))
        (root / one / 'ref.md').unlink()
        put('plugins/p/skills/three/ref.md', '[t](../two/SKILL.md)')
        expect('from a skill outside the set into it fails', len(check(root, lst)) == 1, check(root, lst))
        (root / 'plugins/p/skills/three/ref.md').unlink()
        for name, bad in [('no reason', {'plugin': 'sdlc'}), ('an unknown plugin', dict(unit, plugin='nope')),
                          ('an unknown skill', dict(group, skills=['p/one', 'p/nope'])),
                          ('two plugins', dict(group, skills=['p/one', 'q/far'])), ('both forms', dict(unit, skills=['sdlc/a']))]:
            rules(units=[bad])
            expect(f'a unit with {name} fails', len(check(root, lst)) == 1, check(root, lst))

        # --run, with Python commands only.
        def verdict(limit=30, skill='one', **checks):
            rules(checks={f'p/{skill}': list(checks.values())})
            lines = []
            return run_skill(root, lst, skill, limit, lines.append), ' | '.join(lines)

        put(one + 'scripts/ok.py', 'print("3 checks")')
        put(one + 'scripts/peer.py', 'open(__file__.replace("one/scripts/peer.py", "two/SKILL.md")); print("ok")')
        put(one + 'scripts/quiet.py', 'import os; print("5 checks" if os.path.exists(__file__.replace("one/scripts/quiet.py", "two")) else "4 checks")')
        put(one + 'scripts/slow.py', 'import time; time.sleep(60)')
        put(one + 'scripts/browser.py', 'raise SystemExit("needs Playwright and a browser")')
        put(one + 'scripts/skips.py', 'print("skip: no Chrome")')
        put(one + 'scripts/node_skip.py', r'print("\u2139 pass 2\n\u2139 skipped 1")')
        put(one + 'scripts/node_none.py', r'print("\u2139 pass 3\n\u2139 skipped 0")')
        put(one + 'scripts/noisy.py', 'import os; print(os.getpid())')
        for name, script, limit, code, word in [
                ('a check that passes alone is the same', 'ok', 30, 0, 'SAME'),
                ('a check that reads a peer is different', 'peer', 30, 1, 'FileNotFoundError'),
                ('a check that silently does less alone is different', 'quiet', 30, 1, '4 checks'),
                ('a time limit is not established', 'slow', 1, 3, 'time limit'),
                ('a missing browser is not established', 'browser', 30, 3, 'needs Playwright'),
                ('a check that skips is not established', 'skips', 30, 3, 'no Chrome'),
                ('a test the node reporter skipped is not established', 'node_skip', 30, 3, '\u2139 skipped 1'),
                ('no skipped test in the node reporter is the same', 'node_none', 30, 0, 'SAME'),
                ('unstable output is not established', 'noisy', 30, 3, 'changes between two runs')]:
            got = verdict(limit, a=f'python3 scripts/{script}.py')
            expect(f'--run: {name}', got[0] == code and word in got[1], got)
        got = verdict(a='python3 scripts/ok.py', b='python3 scripts/peer.py')
        expect('--run: one different command decides', got[0] == 1, got)
        rules()
        expect('--run: a skill with no check is not established', run_skill(root, lst, 'two', 9, lambda m: None) == 3)
        expect('--run: an unknown skill is a usage error', run_skill(root, lst, 'nope', 9, lambda m: None) == 2)
    print(f'{len(misses)} failed' if misses else 'PASS')
    return 1 if misses else 0


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command', nargs='?', choices=['selftest'])
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--list', type=Path, help=f'the list file (default <root>/{LIST})')
    parser.add_argument('--run', metavar='SKILL')
    parser.add_argument('--timeout', type=float, default=300)
    args = parser.parse_args()
    listed = args.list or args.root / LIST
    if args.command:
        sys.exit(selftest())
    sys.exit(run_skill(args.root, listed, args.run, args.timeout) if args.run else static(args.root, listed))
