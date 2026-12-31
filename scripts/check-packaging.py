#!/usr/bin/env python3
"""Check both host catalogs and packaged entry points without installing anything."""
import sys

SKILL_LIMIT = 18000


def guide_size(skill, text, *, always=False):
    """The limit is exclusive, as in the original packaging check."""
    size = len(text)
    room = SKILL_LIMIT - size
    if not always and room >= 300:
        return True, ''
    message = f'{skill}: {size} characters, limit {SKILL_LIMIT}, room {room}'
    if room <= 0:
        return False, message + ' (must be below the limit, move detail into references/)'
    return True, message


def single_guide(path):
    try:
        with open(path, encoding='utf-8') as file:
            fits, line = guide_size(path, file.read(), always=True)
    except (OSError, ValueError) as exc:
        print('FAIL:', exc, file=sys.stderr)
        return 1
    print(line)
    return 0 if fits else 1


# The one-file command needs none of the repository validators or their imports.
if __name__ == '__main__' and len(sys.argv) == 3 and sys.argv[1] == '--sizes' and not sys.argv[2].startswith('-'):
    sys.exit(single_guide(sys.argv[2]))


import argparse
import json
from pathlib import Path
import re
import shlex
import subprocess
import tempfile
from urllib.parse import unquote

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_agent_access
import check_skill_independence
import context_review

# claude.ai cuts a skill description at 1024 characters and strips angle-bracket tags from it (T-0891).
DESCRIPTION_LIMIT = 1024
# A plugin whose entry skill is not named after it (the context plugin kept its skill name, T-0793).
ENTRY_SKILL = {'context': 'context-system', 'dev-tools': None, 'design': None, 'brand-design': None, 'rsi': None, 'code-projects': None}


def check_installs(readme):
    """Check each marketplace add example, including the old /plugin shorthand."""
    errors = []
    text = readme.read_text().replace('\\\n', '')
    for match in re.finditer(r'\bmarketplace\s+add\s+([^\n`;&|]+)', text):
        args = match[1]
        if not re.search(r'\bkimgranlund/nonoun-work(?![\w-])', args, re.I):
            continue
        try:
            words = shlex.split(re.split(r'\s+#', args, maxsplit=1)[0])
        except ValueError as exc:
            errors.append(f'{readme}: invalid marketplace command: {exc}')
            continue
        source = next((w for w in words if 'kimgranlund/nonoun-work' in w.lower()), '')
        codex = re.search(r'\bcodex\s+plugin\s+$', text[:match.start()])
        if codex:
            pinned = '#' not in source and ('--ref=stable' in words or
                      any(pair == ('--ref', 'stable') for pair in zip(words, words[1:])))
        else:
            pinned = source.partition('#')[2] == 'stable'
        if not pinned:
            errors.append(f'{readme}: use stable for marketplace add {args.strip()}')
    return errors


def check(root):
    errors = []
    def require(ok, message):
        if not ok:
            errors.append(message)
    catalogs = []
    for host, rel in [('codex', '.agents/plugins/marketplace.json'),
                      ('claude', '.claude-plugin/marketplace.json')]:
        catalog = json.loads((root / rel).read_text())
        entries = catalog['plugins']
        names = [entry['name'] for entry in entries]
        require(len(names) == len(set(names)), f'{host}: duplicate plugin names')
        catalogs.append(set(names))
        for entry in entries:
            name = entry['name']
            source = entry['source']['path'] if host == 'codex' else entry['source']
            require(source == f'./plugins/{name}', f'{host}: wrong source for {name}')
            require((root / source).is_dir(), f'{host}: missing source for {name}')
    require(catalogs[0] == catalogs[1] == {'sdlc', 'context', 'dev-tools', 'design', 'brand-design', 'rsi', 'code-projects'},
            'catalogs must contain every peer plugin')
    for name in sorted(catalogs[0]):
        plugin = root / 'plugins' / name
        if (plugin / 'README.md').is_file():
            errors.extend(check_installs(plugin / 'README.md'))
        codex = json.loads((plugin / '.codex-plugin/plugin.json').read_text())
        claude = json.loads((plugin / '.claude-plugin/plugin.json').read_text())
        for key in ('name', 'version', 'description', 'author'):
            require(codex.get(key) == claude.get(key), f'{name}: {key} differs by host')
        require(codex['name'] == name, f'{name}: identity mismatch')
        require(codex['skills'] == './skills/', f'{name}: nonstandard skill location')
        for skill in (plugin / 'skills').glob('*/SKILL.md'):
            text = skill.read_text()
            require(text.startswith('---\n'), f'{skill}: missing frontmatter')
            # The host re-injects a skill body after compaction, capped at 20,000 characters (T-0659).
            fits, message = guide_size(skill, text)
            if fits and message:
                print('NOTICE:', message)
            require(fits, message)
            errors.extend(check_description(skill, text))
        entry = ENTRY_SKILL.get(name, name)  # None: a skill collection with no skill named after the plugin
        require(entry is None or (plugin / 'skills' / entry / 'SKILL.md').is_file(), f'{name}: missing entry point')
    sdlc = root / 'plugins/sdlc'
    require(not (sdlc / 'hooks/hooks.json').exists(), 'Claude hooks leak into Codex discovery')
    manifest = json.loads((sdlc / '.claude-plugin/plugin.json').read_text())
    hooks = sdlc / manifest['hooks']
    require(hooks.is_file(), 'Claude hook configuration missing')
    hook_data = json.loads(hooks.read_text())
    pre = hook_data['hooks']['PreToolUse']
    require(len(pre) == 4, 'Claude hook routes lost')
    require(any(r.get('matcher') == 'Edit|Write|NotebookEdit' and 'warn-handoff-edit.sh' in json.dumps(r) for r in pre),
            'Claude handoff-freeze hook route lost')
    errors += check_plugin_hooks(root / 'plugins/rsi')
    for skill in (sdlc / 'skills').glob('*/SKILL.md'):
        if skill.parent.name != 'sdlc':
            require('${CLAUDE_PLUGIN_ROOT}/skills/sdlc/SKILL.md' in skill.read_text(), f'{skill}: missing Codex route')
    for path in [p for n in ('context', 'dev-tools', 'brand-design', 'rsi', 'code-projects') for p in (root / 'plugins' / n / 'skills').rglob('*.md')]:
        # Contract templates use illustrative paths inside fenced examples and inline code.
        text = re.sub(r'`[^`\n]*`', '', re.sub(r'```.*?```', '', path.read_text(), flags=re.S))
        for target in re.findall(r'\]\(([^)]+)\)', text):
            if '://' not in target and not target.startswith('#'):
                require((path.parent / target.split('#')[0]).exists(), f'{path}: broken link {target}')
    errors += check_design(root / 'plugins/design')
    errors += check_personal_script_paths(root)
    errors += check_workflows(root)
    errors += check_routing_probes(root)
    errors += check_skill_independence.check(root)  # each skill works from its own folder (T-1289)
    errors += check_agent_access.check(root)  # each agent is declared a reader or a writer (T-1299)
    errors += check_histories(root)
    errors += check_conflict_markers(root)
    return errors


# T-1416: existing omissions only, by plugin and exact version. The first
# two design releases predate its own history. No version range is exempt.
HISTORY_GAPS = {
    'design': {'0.1.0', '0.2.0', '0.10.3', '0.10.4', '0.10.5'},
    'context': {'0.16.0', '0.17.0'},
    'code-projects': {'0.4.0', '0.4.1', '0.4.2', '0.4.3', '0.4.4'},
}


def history_errors(reports, histories):
    """Compare the release overview (including unchanged plugins) and old version tables with section headings."""
    headings = {name: set(re.findall(r'^## \[(\d+\.\d+\.\d+)\](?=\s|$)', text, re.M))
                for name, text in histories.items()}
    missing = {}
    for report, text in reports:
        overview = text.partition('\n## ')[0]
        pairs = re.findall(r'`([\w-]+)`\s+(\d+\.\d+\.\d+)\b', overview)
        pairs += re.findall(r'^\|\s*`([\w-]+)`\s*\|\s*(\d+\.\d+\.\d+)\s*\|', text, re.M)
        # Release 0.38.0 also records the last version under the old name.
        pairs += [('context', v) for v in re.findall(r'renamed from `progressive-context` \((\d+\.\d+\.\d+)', text)]
        for name, version in pairs:
            if name in headings and version not in headings[name] and version not in HISTORY_GAPS.get(name, ()):
                missing.setdefault((name, version), report)
    return [f'plugins/{name}/CHANGELOG.md: missing [{version}] from {report}'
            for (name, version), report in sorted(missing.items())]


def check_histories(root):
    # As in prepare-release.py, only plugins with their own history get sections.
    histories = {path.parent.name: path.read_text() for path in (root / 'plugins').glob('*/CHANGELOG.md')}
    reports = sorted((root / 'docs/reports').glob('*release-[0-9]*.md'))
    if not reports:
        return ['docs/reports: no release reports found']
    errors = [f'plugins/{name}/CHANGELOG.md: missing history' for name in sorted(HISTORY_GAPS.keys() - histories.keys())]
    return errors + history_errors(((path.name, path.read_text()) for path in reports), histories)


def check_wired(root):
    """check(root), plus an error when check() does not hand on what the agent access list (T-1299) or the search for
    conflict markers (T-1350) reports."""
    global check_conflict_markers
    access, markers = check_agent_access.check, check_conflict_markers
    planted = {'planted agent access error': 'check_agent_access.check', 'planted conflict marker': 'check_conflict_markers'}
    check_agent_access.check = lambda path: access(path) + ['planted agent access error']
    check_conflict_markers = lambda path: markers(path) + ['planted conflict marker']
    try:
        errors = check(root)
    finally:
        check_agent_access.check, check_conflict_markers = access, markers
    return [error for error in errors if error not in planted] + [
        f'check-packaging.py: check() leaves out the errors of {name}' for error, name in planted.items() if error not in errors]


# The four lines a merge leaves in a file, at the start of a line. A quoted marker, as in a test, is not at the start.
CONFLICT_MARKER = r'^(<{7}|>{7}|\|{7})([[:space:]]|$)|^={7}[[:space:]]*$'


def check_conflict_markers(root):
    """No tracked text file holds a conflict marker, also in a commit made on main, which no lane guard reads (T-1350).
    The files are read as they are on disk. A copy of the tree without git is searched whole."""
    found = subprocess.run(['git', '-C', str(root), '-c', 'grep.fallbackToNoIndex=true', 'grep', '--no-color', '--no-column',
                            '-nIzE', CONFLICT_MARKER], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if found.returncode > 1:
        return [f'conflict markers: git grep failed: {found.stderr.decode(errors="replace").strip()}']
    hits = [line.split('\0', 2) for line in found.stdout.decode(errors='replace').split('\n') if line]
    return [f'{path}:{number}: conflict marker: {text.strip()[:60]}' for path, number, text in hits]


def check_routing_probes(root):
    """Every model-invocable skill has its routing probes, so a pull request fails before the release does (T-1251)."""
    probes = 'scripts/context_review_probes.json'
    data = json.loads((root / probes).read_text())
    return [f'{skill}: needs exactly 2 positive and 1 near-miss probe in {probes}'
            for skill in context_review.probe_gaps(context_review.collect(root), data)]


# A script run through a personal skills folder (~/.claude/skills/<name>/scripts/) exists on one machine only (T-1066).
# A placeholder name such as <x> is explanation, not a path, so the folder name must be literal.
PERSONAL_SCRIPT = re.compile(r'(?:~|\$HOME|\$\{HOME\})/\.claude/skills/[A-Za-z0-9._-]+/scripts/')


def check_personal_script_paths(root):
    """No SKILL.md or references/**/*.md of any plugin tells the model to run a script from a personal skills folder."""
    errors = []
    for skill in sorted((root / 'plugins').glob('*/skills/*')):
        for path in [skill / 'SKILL.md', *sorted((skill / 'references').rglob('*.md'))]:
            if not path.is_file():
                continue
            for number, line in enumerate(path.read_text().splitlines(), 1):
                if PERSONAL_SCRIPT.search(line):
                    errors.append(f'{path.relative_to(root)}:{number}: runs a script through a personal ~/.claude/skills path; '
                                  'use a path inside the plugin')
    return errors


def check_plugin_hooks(plugin):
    """A plugin that ships Claude hooks (rsi, T-0898): the Claude manifest names a hooks file inside the plugin,
    every command runs a file through ${CLAUDE_PLUGIN_ROOT} that exists inside the plugin, the Codex manifest
    names no hooks, and no hooks file sits where Codex discovers one (T-0904: Codex 0.166.0 lists a plugin's
    hooks/hooks.json; root hooks.json is the documented Codex location)."""
    errors = []
    manifest = json.loads((plugin / '.claude-plugin/plugin.json').read_text())
    codex = json.loads((plugin / '.codex-plugin/plugin.json').read_text())
    if 'hooks' in codex:
        errors.append(f'{plugin.name}: Codex manifest names Claude hooks')
    for leak in ('hooks/hooks.json', 'hooks.json'):
        if (plugin / leak).exists():
            errors.append(f'{plugin.name}: Claude hooks leak into Codex discovery: {leak}')
    if 'hooks' not in manifest:
        return errors + [f'{plugin.name}: Claude manifest names no hooks file']
    hooks = (plugin / manifest['hooks']).resolve()
    if not hooks.is_relative_to(plugin.resolve()) or not hooks.is_file():
        return errors + [f'{plugin.name}: hook configuration missing or outside the plugin']
    commands = [h.get('command', '') for routes in json.loads(hooks.read_text())['hooks'].values()
                for route in routes for h in route.get('hooks', [])]
    if not commands:
        errors.append(f'{plugin.name}: hook routes lost')
    for command in commands:
        paths = re.findall(r'\$\{CLAUDE_PLUGIN_ROOT\}/([^"\s]+)', command)
        target = (plugin / paths[0]).resolve() if paths else None
        if not target or not target.is_relative_to(plugin.resolve()) or not target.is_file():
            errors.append(f'{plugin.name}: hook command leaves the plugin root or names a missing file: {command}')
    return errors


def frontmatter_description(text):
    """The description as a YAML parser reads it, standard library only: plain, quoted, folded (>) and literal (|)."""
    front = re.match(r'---\n(.*?)\n---', text, flags=re.S)
    lines = front.group(1).split('\n') if front else []
    for i, line in enumerate(lines):
        if not line.startswith('description:'):
            continue
        head = line[len('description:'):].strip()
        body, last = [], True  # last: the key ends the front matter, so a block keeps no final line break
        for more in lines[i + 1:]:
            if more.strip() and not more[0].isspace():
                last = False
                break
            body.append(more)
        while body and not body[-1].strip():
            body.pop()
        if head[:1] in '>|':
            indent = min((len(b) - len(b.lstrip()) for b in body if b.strip()), default=0)
            block = [b[indent:] for b in body]
            if head[0] == '|':
                value = '\n'.join(block)
            else:
                value = re.sub(r'(?<!\n)\n(?!\n)', ' ', '\n'.join(block)).replace('\n\n', '\n')
            return value if head.endswith('-') or last else value + '\n'
        joined = ' '.join([head] + [b.strip() for b in body if b.strip()])
        if joined.startswith('"'):
            return json.loads(joined)
        if joined.startswith("'"):
            return joined[1:-1].replace("''", "'")
        return joined
    return ''


def check_description(skill, text):
    """claude.ai cuts a description over the limit and strips angle-bracket tags (T-0891)."""
    description = frontmatter_description(text)
    errors = []
    if len(description) > DESCRIPTION_LIMIT:
        errors.append(f'{skill}: description {len(description)} characters, limit {DESCRIPTION_LIMIT}')
    tags = re.findall(r'<[^>]*>', description)
    if tags:
        errors.append(f'{skill}: description contains angle-bracket tags {tags}, which claude.ai strips')
    return errors


def check_design(plugin):
    """Design skills share files by relative path (T-0791): no entry point, so each skill is named for its folder,
    a link that stays inside its skill lands on a file, and a link that leaves it lands on a file in this plugin;
    another plugin's skill is named, not linked. Read: inline links `[text](path)`, with or without a double-quoted
    title; `#anchor` is dropped and percent-encoding decoded; code between runs of three backticks is skipped.
    Other link and fence forms are not read.
    A link whose next folder is not kebab-case (`Projects/ui-kit/...`) points at a user checkout and is not gated."""
    errors = []
    skills = plugin / 'skills'
    kebab = re.compile(r'[a-z0-9][a-z0-9-]*')
    names = {path.name for path in skills.iterdir() if path.is_dir()}
    for skill in sorted(skills.glob('*/SKILL.md')):
        name = re.search(r'^name:\s*(\S+)', skill.read_text(), flags=re.M)
        if not name or name.group(1) != skill.parent.name:
            errors.append(f'{skill}: frontmatter name must be {skill.parent.name}')
    for path in sorted(skills.rglob('*.md')):
        home = (skills / path.relative_to(skills).parts[0]).resolve()
        text = re.sub(r'```.*?```', '', path.read_text(), flags=re.S)
        for target in re.findall(r'\]\(([^)\s]+)(?:\s+"[^"]*")?\)', text):
            if '://' in target or target.startswith(('#', 'mailto:')):
                continue
            file = Path(unquote(target.split('#')[0]))
            resolved = (path.parent / file).resolve()
            if resolved.is_relative_to(home):
                if resolved.exists():
                    continue
                folders = [part for part in file.parts[:-1] if part != '..']
                # A link that names a sibling skill but climbs too little still lands in its own folder.
                if names.intersection(resolved.relative_to(home).parts):
                    errors.append(f'{path}: broken cross-skill link {target}')
                elif not folders or kebab.fullmatch(folders[0]):
                    errors.append(f'{path}: broken link {target}')
                continue
            if not resolved.is_relative_to(plugin.parent.resolve()):
                continue
            parts = resolved.relative_to(plugin.parent.resolve()).parts
            if not kebab.fullmatch(parts[0]) or (parts[0] == plugin.name and len(parts) > 2 and not kebab.fullmatch(parts[2])):
                continue
            if parts[0] != plugin.name:
                errors.append(f'{path}: link {target} leaves the plugin; name the skill instead')
            elif not resolved.exists():
                errors.append(f'{path}: broken cross-skill link {target}')
    return errors


def check_workflows(root):
    """Hosted CI costs money (T-0554): one release workflow, triggered only by v* tags and manual dispatch."""
    errors = []
    workflows = sorted((root / '.github/workflows').glob('*.y*ml'))
    if [w.name for w in workflows] != ['release-check.yml']:
        return [f'.github/workflows must hold only release-check.yml, found {[w.name for w in workflows]}']
    text = workflows[0].read_text()
    block = re.search(r'^on:\n((?:[ \t]+.*\n|\n)*)', text, flags=re.M)
    if not block:
        return ['release-check.yml: no on: block']
    triggers = re.findall(r'^  (\w[\w-]*):', block.group(1), flags=re.M)
    if sorted(triggers) != ['push', 'workflow_dispatch']:
        errors.append(f'release-check.yml: triggers must be push and workflow_dispatch, found {triggers}')
    push = re.search(r'^  push:\n((?:    .*\n)*)', block.group(1), flags=re.M)
    keys = re.findall(r'^    (\w[\w-]*):', push.group(1), flags=re.M) if push else []
    if keys != ['tags'] or not re.search(r"^      - ['\"]?v\*['\"]?$", push.group(1), flags=re.M):
        errors.append(f'release-check.yml: push must filter on v* tags only, found keys {keys}')
    if 'timeout-minutes:' not in text:
        errors.append('release-check.yml: missing timeout-minutes')
    return errors


def selftest():
    """check_design against a scratch plugin: a missing file inside a skill fails; the unreported forms pass."""
    broken = [('SKILL.md', '[x](references/none.md)', 'references/none.md'),
              ('SKILL.md', '[x](references/none.md "A title")', 'references/none.md'),
              ('SKILL.md', '[x](references/none.md#part)', 'references/none.md#part'),
              ('SKILL.md', '[x](references/no%20such.md)', 'references/no%20such.md'),
              ('references/guide.md', '[x](none.md)', 'none.md')]
    fine = ['[x](references/there.md)',
            '[x](references/there.md "A title")',
            '[x](references/there.md#part)',
            '[x](references/two%20words.md)',
            '```\n[x](references/none.md)\n```',
            '[x](https://example.com/none.md)',
            '[x](mailto:someone@example.com)',
            '[x](#part)',
            '[x](Projects/ui-kit/none.md)',
            '[x](../../../Projects/ui-kit/none.md)']
    cases = broken + [('SKILL.md', body, None) for body in fine]
    failures = []
    for room, expected, notice in [(300, True, False), (299, True, True), (0, False, True), (-1, False, True)]:
        text = 'é' * (SKILL_LIMIT - room)
        fits, message = guide_size('SKILL.md', text)
        single, line = guide_size('SKILL.md', text, always=True)
        if (fits, bool(message), single) != (expected, notice, expected) or (notice and message != line) or not (
                f'{len(text)} characters, limit {SKILL_LIMIT}, room {room}' in line):
            failures.append(f'guide with {room} left: {fits}, {message!r}, {single}, {line!r}')
    for name, body, target in cases:
        with tempfile.TemporaryDirectory() as tmp:
            skill = Path(tmp).resolve() / 'design/skills/a'
            (skill / 'references').mkdir(parents=True)
            for existing in ('there.md', 'two words.md'):
                (skill / 'references' / existing).write_text('text\n')
            (skill / 'SKILL.md').write_text('---\nname: a\n---\n')
            path = skill / name
            path.write_text(f'---\nname: a\n---\n{body}\n')
            errors = check_design(skill.parents[1])
            expected = [] if target is None else [f'{path}: broken link {target}']
            if errors != expected:
                failures.append(f'{name} {body!r}: expected {expected}, got {errors}')
    reports = [('old.md', '| `example` | 0.1.0 | renamed from `progressive-context` (0.2.0, earlier) |'),
               ('new.md', 'Marketplace release: `example` 0.2.0 and `design` 0.10.3; `other` 0.10.3 unchanged.')]
    histories = {'example': '## [0.1.0]\n## [0.2.0] - date', 'design': '', 'context': '## [0.2.0]', 'other': '## [0.10.3]'}
    if history_errors(reports, histories):
        failures.append('complete histories and the exact recorded exception must pass')
    for name, version, source in [('example', '0.1.0', 'old.md'), ('example', '0.2.0', 'new.md'),
                                  ('context', '0.2.0', 'old.md'), ('other', '0.10.3', 'new.md')]:
        changed = histories[name].replace(f'## [{version}]', f'mention [{version}]')
        if history_errors(reports, {**histories, name: changed}) != [
                f'plugins/{name}/CHANGELOG.md: missing [{version}] from {source}']:
            failures.append(f'missing {name} {version} must fail even with a mention in prose')
    with tempfile.TemporaryDirectory() as tmp:
        readme = Path(tmp) / 'README.md'
        repo = 'kimgranlund/nonoun-work'
        codex = f'codex plugin marketplace add https://github.com/{repo}.git'
        claude = f'claude plugin marketplace add https://github.com/{repo}.git'
        readme.write_text(f'{codex} --ref stable\n{claude}#stable --scope user\n')
        if check_installs(readme):
            failures.append('released marketplace commands must pass')
        for command in (f'/plugin marketplace add {repo}', codex, f'{codex} --ref stable-old',
                        f'{claude}#main --scope user', f'{claude} #stable',
                        codex.replace('kimgranlund/', 'kimgranlund/\\\n'), f'{codex} # --ref stable'):
            readme.write_text(f'{codex} --ref stable\n{command}\n')
            if not check_installs(readme):
                failures.append(f'unreleased marketplace command must fail: {command}')
    markers = marker_failures()
    for failure in failures + markers:
        print('FAIL:', failure, file=sys.stderr)
    if not failures and not markers:
        print(f'PASS: {len(cases)} design link cases, four guide sizes, marketplace installs and the history and conflict marker cases')
    return not failures and not markers


def marker_failures():
    """check_conflict_markers against a scratch repository. The markers are put together here: this file is searched too."""
    ours, base, half, theirs = '<' * 7, '|' * 7, '=' * 7, '>' * 7
    red = [f'{ours} HEAD', ours, f'{base} 1a2b3c4', base, half, f'{theirs} lane/T-1', theirs, f'{half}\r', f'{ours}\tx']
    green = [f'    {ours} HEAD', f"'{ours} HEAD'", f'> {theirs} x', f'{ours}<', f'{half}=', f'{half} text', ours[1:], half[1:], f'x {half}']
    failures = []
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()

        def expect(name, wanted):
            errors = check_conflict_markers(root)
            if errors != wanted:
                failures.append(f'conflict markers, {name}: expected {wanted}, got {errors}')

        def git(*args):
            subprocess.run(['git', '-C', str(root), *args], check=True, stdout=subprocess.PIPE)

        (root / 'docs').mkdir()
        file = root / 'docs/a b.md'
        file.write_text('one\ntwo\n')
        git('init', '-q')
        git('add', '-A')
        git('config', 'grep.column', 'true')
        git('config', 'color.ui', 'always')
        expect('a clean tree', [])
        for line in red:
            file.write_bytes(f'one\n{line}\ntwo\n'.encode())
            expect(f'{line!r}', [f'docs/a b.md:2: conflict marker: {line.strip()}'])
        for line in green:
            file.write_text(f'one\n{line}\ntwo\n')
            expect(f'{line!r}', [])
        file.write_bytes(f'\0\n{ours} HEAD\n'.encode())
        expect('a binary file', [])
        file.write_text('one\n')
        (root / 'new.md').write_text(f'{ours} HEAD\n')
        expect('a file that git does not track', [])
        (root / '.git/index').write_text('broken')
        errors = check_conflict_markers(root)
        if len(errors) != 1 or not errors[0].startswith('conflict markers: git grep failed: '):
            failures.append(f'conflict markers, a broken index: {errors}')
        (root / '.git').rename(root / 'was-git')
        expect('a copy without git', ['new.md:1: conflict marker: ' + ours + ' HEAD'])
    return failures


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--selftest', action='store_true', help='test sizes, links, installs, histories and conflict markers on scratch files')
    mode.add_argument('--sizes', type=Path, metavar='PATH', help='check just one skill guide')
    args = parser.parse_args()
    if args.selftest:
        sys.exit(0 if selftest() else 1)
    try:
        if args.sizes:
            sys.exit(single_guide(args.sizes))
        errors = check_agent_access.selftest_failures() + check_wired(args.root)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        errors = [str(exc)]
    for error in errors:
        print('FAIL:', error, file=sys.stderr)
    if errors:
        sys.exit(1)
    print('PASS: catalog parity, identity, skill routes, sizes and descriptions, Claude hooks outside Codex discovery (sdlc, rsi), context, brand-design, rsi, code-projects and design links and CI triggers, no script run from a personal skills folder, routing probes, skill independence, agent access, plugin histories, no conflict marker')
