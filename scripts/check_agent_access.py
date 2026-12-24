#!/usr/bin/env python3
"""Is every agent declared a reader or a writer, and does each reader's tool line keep that? (T-1299)

Usage:
  check_agent_access.py [--root <repo>]
      Compare scripts/agent-access.json with every plugins/*/agents/*.md. Exit 1 with one line per problem.
      scripts/check-packaging.py runs this and the cases below, so `check.sh --fast` does too.
  check_agent_access.py selftest

The list file maps each agent file to {"access": "reader" or "writer", "reason": one line}. A reader changes no
project file with Edit, Write or NotebookEdit. What it does through a shell command is not checked here.

The tools an agent can use are those its `tools` names, or all of them without that line, less those its
`disallowedTools` names. `memory` gives an agent Edit and Write whatever `tools` says. A form this reads
wrongly counts as access, so a reader fails and does not slip through.

The sdlc readers keep Write: SDLC_READONLY_ROLES in plugins/sdlc/hooks/_role.sh names them, and a hook limits their
Write to a report. The list and that line must agree on every sdlc agent. A role file with generated level files
(verifier.md beside verifier-L1.md) is judged by its role, because the level files carry the tool line.
"""
import argparse
import json
from pathlib import Path
import re
import sys
import tempfile

LIST = 'scripts/agent-access.json'
ROLE_HOOK = 'plugins/sdlc/hooks/_role.sh'
SDLC = 'plugins/sdlc/agents/'


def names(front, key):
    """The tool names of one front matter key, None without the key. `Edit(docs/**)` reads as `Edit(`, a part of a tool."""
    found = re.search(r'^%s:(.*(?:\n[ \t\-].*)*)' % key, front, flags=re.M)
    if not found:
        return None
    value = re.sub(r'(^|\s)#.*', '', found.group(1))
    return set(re.findall(r'[\w*]+\(?', re.sub(r'\([^)]*\)', '(', value)))


def can_use(text, tool):
    """True when an agent file with this text leaves the tool open."""
    front = re.match(r'---\n(.*?)\n---', text, flags=re.S)
    front = front.group(1) if front else ''
    tools = names(front, 'tools')
    if tool in (names(front, 'disallowedTools') or ()):
        return False
    if tool in ('Edit', 'Write') and names(front, 'memory'):
        return True
    return not tools or bool(tools & {tool, tool + '(', '*'})


def check(root):
    """The error messages, empty when the list and the agent files agree."""
    errors = []

    def pairs(items):
        keys = [key for key, _ in items]
        errors.extend(f'{LIST}: {key} is there twice' for key in sorted({k for k in keys if keys.count(k) > 1}))
        return dict(items)

    listed = json.loads((root / LIST).read_text(), object_pairs_hook=pairs)
    files = {path.relative_to(root).as_posix(): path for path in root.glob('plugins/*/agents/*.md')}
    lines = re.findall(r'^SDLC_READONLY_ROLES="([^"]*)"', (root / ROLE_HOOK).read_text(), flags=re.M)
    if len(lines) != 1:
        return errors + [f'{ROLE_HOOK}: needs one SDLC_READONLY_ROLES="..." line, found {len(lines)}']
    readonly = lines[0].split()
    errors += [f'{name}: not in {LIST}; add it as reader or writer with a reason' for name in sorted(set(files) - set(listed))]
    for name, entry in sorted(listed.items()):
        if name not in files:
            errors.append(f'{name}: in {LIST}, but there is no such agent file')
            continue
        access, reason = entry.get('access'), entry.get('reason')
        if not isinstance(reason, str) or not reason.strip() or '\n' in reason:
            errors.append(f'{name}: needs a reason of one line in {LIST}')
        if access not in ('reader', 'writer'):
            errors.append(f'{name}: access must be reader or writer, not {access!r}')
            continue
        role = re.sub(r'-L\d+$', '', files[name].stem) if name.startswith(SDLC) else None
        limited = role in readonly
        if access == 'writer':
            if limited:
                errors.append(f'{name}: a writer, but SDLC_READONLY_ROLES lists {role}')
            continue
        if role and not limited:
            errors.append(f'{name}: a reader, but SDLC_READONLY_ROLES leaves out {role}')
        if role == files[name].stem and any(re.fullmatch(re.escape(SDLC + role) + r'-L\d+\.md', other) for other in files):
            continue
        text = files[name].read_text()
        for tool in ('Edit', 'NotebookEdit', 'Write'):
            if can_use(text, tool) and not (tool == 'Write' and limited):
                errors.append(f'{name}: a reader that can use {tool}')
    return errors


def selftest_failures():
    """Each case plants one thing beside clean neighbours of every kind and expects exactly the messages named."""
    closed = 'disallowedTools: Edit, NotebookEdit'
    reader, writer = {'access': 'reader', 'reason': 'r'}, {'access': 'writer', 'reason': 'w'}
    a, scout, level = 'plugins/a/agents/x.md', 'plugins/sdlc/agents/scout.md', 'plugins/sdlc/agents/scout-L1.md'
    clean = {'plugins/a/agents/look.md': ('tools: Read, Grep, Glob', reader),
             'plugins/a/agents/make.md': ('model: opus', writer),
             scout: ('model: opus', reader), level: (closed, reader),
             'plugins/sdlc/agents/live.md': ('model: opus', writer)}
    gone = f'in {LIST}, but there is no such agent file'
    can = 'a reader that can use '
    everything = [f'{a}: {can}Edit', f'{a}: {can}NotebookEdit', f'{a}: {can}Write']
    cases = [
        ('clean neighbours', {}, []),
        ('not listed', {a: ('tools: Read', None)}, [f'{a}: not in {LIST}; add it as reader or writer with a reason']),
        ('no such file', {a: (None, reader)}, [f'{a}: {gone}']),
        ('no such file, a writer', {a: (None, writer)}, [f'{a}: {gone}']),
        ('no reason', {a: ('tools: Read', {'access': 'reader'})}, [f'{a}: needs a reason of one line in {LIST}']),
        ('blank reason', {a: ('tools: Read', {'access': 'reader', 'reason': ' '})}, [f'{a}: needs a reason of one line in {LIST}']),
        ('two-line reason', {a: ('tools: Read', {'access': 'reader', 'reason': 'r\nr'})}, [f'{a}: needs a reason of one line in {LIST}']),
        ('another access', {a: ('tools: Read', {'access': 'both', 'reason': 'r'})}, [f"{a}: access must be reader or writer, not 'both'"]),
        ('Edit', {a: ('tools: Read, Edit', reader)}, [f'{a}: {can}Edit']),
        ('NotebookEdit', {a: ('tools: Read, NotebookEdit', reader)}, [f'{a}: {can}NotebookEdit']),
        ('Write', {a: ('tools: Read, Write', reader)}, [f'{a}: {can}Write']),
        ('no tool line', {a: ('model: opus', reader)}, everything),
        ('empty tools', {a: ('tools:', reader)}, everything),
        ('every tool', {a: ('tools: "*"', reader)}, everything),
        ('part of Edit', {a: ('tools: Read, Edit(docs/**)', reader)}, [f'{a}: {can}Edit']),
        ('part of Edit disallowed', {a: ('disallowedTools: Edit(docs/**), NotebookEdit, Write', reader)}, [f'{a}: {can}Edit']),
        ('commented out', {a: ('disallowedTools: Edit, NotebookEdit # Write', reader)}, [f'{a}: {can}Write']),
        ('disallowed wins', {a: ('tools: Read, Edit\ndisallowedTools: Edit', reader)}, []),
        ('quoted list', {a: ('tools: ["Read", "Edit"]', reader)}, [f'{a}: {can}Edit']),
        ('list on lines', {a: ('tools:\n  - Read\n  - Edit\nmodel: opus', reader)}, [f'{a}: {can}Edit']),
        ('list at the margin', {a: ('tools:\n- Read\n- Edit\nmodel: opus', reader)}, [f'{a}: {can}Edit']),
        ('memory', {a: ('tools: Read\nmemory: project', reader)}, [f'{a}: {can}Edit', f'{a}: {can}Write']),
        ('an sdlc role name in another plugin', {'plugins/a/agents/scout.md': (closed, reader)}, [f'plugins/a/agents/scout.md: {can}Write']),
        ('sdlc level with Edit', {level: ('disallowedTools: NotebookEdit', reader)}, [f'{level}: {can}Edit']),
        ('sdlc level with NotebookEdit', {level: ('disallowedTools: Edit', reader)}, [f'{level}: {can}NotebookEdit']),
        ('sdlc role with no level file', {level: (None, None)}, [f'{scout}: {can}Edit', f'{scout}: {can}NotebookEdit']),
        ('sdlc reader the hook leaves out', {'plugins/sdlc/agents/new.md': ('tools: Read', reader)},
         ['plugins/sdlc/agents/new.md: a reader, but SDLC_READONLY_ROLES leaves out new']),
        ('sdlc writer the hook lists', {scout: ('model: opus', writer)}, [f'{scout}: a writer, but SDLC_READONLY_ROLES lists scout']),
        ('sdlc level writer the hook lists', {level: (closed, writer)}, [f'{level}: a writer, but SDLC_READONLY_ROLES lists scout']),
    ]
    hook = 'SDLC_READONLY_ROLES=" scout verifier "\n'
    failures = []

    def run(label, agents, expected, hook=hook, twice=''):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name, (front, _) in agents.items():
                if front is not None:
                    (root / name).parent.mkdir(parents=True, exist_ok=True)
                    (root / name).write_text(f'---\nname: x\n{front}\n---\ndisallowedTools: Edit, NotebookEdit, Write\n')
            for name, text in ((ROLE_HOOK, hook),
                               (LIST, '{' + twice + json.dumps({n: e for n, (_, e) in agents.items() if e})[1:])):
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                (root / name).write_text(text)
            got = check(root)
        if got != expected:
            failures.append(f'agent access case "{label}": expected {expected}, got {got}')

    for label, planted, expected in cases:
        run(label, {**clean, **planted}, expected)
    run('listed twice', clean, [f'{LIST}: {scout} is there twice'], twice=f'"{scout}": {json.dumps(writer)}, ')
    run('no hook line', clean, [f'{ROLE_HOOK}: needs one SDLC_READONLY_ROLES="..." line, found 0'], hook='x=1\n')
    run('two hook lines', clean, [f'{ROLE_HOOK}: needs one SDLC_READONLY_ROLES="..." line, found 2'], hook=hook * 2)
    return failures


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command', nargs='?', choices=['selftest'])
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    try:
        problems = selftest_failures() if args.command else check(args.root)
    except (OSError, ValueError, AttributeError) as exc:
        problems = [str(exc)]
    for problem in problems:
        print('FAIL:', problem, file=sys.stderr)
    if problems:
        sys.exit(1)
    print('PASS: agent access', 'cases' if args.command else 'list')
