#!/usr/bin/env python3
"""Reference check for code-projects:context and code-projects:memory on a fixture repository (T-1117, #308).

Standard library only, so it runs where the Context plugin is not installed. It models the rules the two skills state:

    check_context.py ROOT                 the routing check (`check:index`) for the repository's profile
    check_context.py ROOT --setup         list the files setup would create for that profile; writes nothing
    check_context.py ROOT --remember FACT memory off: append FACT to the one designated Facts home, once

Profile: the lean repository profile when the root AGENTS.md says it follows it, otherwise the full layout (the
skill's existing defaults). An INDEX.md declares its role on its first line (`<!-- index: authored -->` or
`<!-- index: generated; source: GLOB; ... -->`); an undeclared one is a generated contents list. A generated index
with `<!-- generated:begin -->` and `<!-- generated:end -->` lines owns only the rows between them (the block Context's
refresh_inventory.py rewrites); links outside it are authored routes, checked for reach but never counted as rows.
Without markers the whole document is the list. Either way the expected rows are the files GLOB matches, sorted.
Exit 0 pass, 1 a check failed, 2 a decision for the person (an ambiguous Facts home); nothing is written on 1 or 2.
"""
import argparse
import re
import sys
from pathlib import Path

LINK = re.compile(r'\]\(([^)\s]+)\)')
ROLE = re.compile(r'<!-- index: (authored|generated; source: (\S+);[^>]*) -->')
FACTS = re.compile(r'^## Facts\s*$', re.M)
BEGIN, END = '<!-- generated:begin -->', '<!-- generated:end -->'


def profile(root):
    entry = root / 'AGENTS.md'
    text = entry.read_text(encoding='utf-8') if entry.is_file() else ''
    return 'lean' if 'lean repository profile' in text.lower() else 'full'


def links(path):
    """(line number, target path) for each relative link in a Markdown file, outside code."""
    out = []
    text = re.sub(r'```.*?```', lambda m: '\n' * m.group(0).count('\n'), path.read_text(encoding='utf-8'), flags=re.S)
    for number, line in enumerate(text.splitlines(), 1):
        for target in LINK.findall(re.sub(r'`[^`]*`', '', line)):
            if '://' not in target and not target.startswith(('#', 'mailto:')):
                out.append((number, target.split('#')[0]))
    return out


def role(path):
    m = ROLE.match(path.read_text(encoding='utf-8'))
    if not m:
        return 'undeclared', None
    return ('authored', None) if m.group(1) == 'authored' else ('generated', m.group(2))


def block(path):
    """(first, last) line numbers inside the generated block, None when unmarked; raise ValueError when malformed."""
    text = path.read_text(encoding='utf-8')
    lines = text.splitlines()
    begins = [n for n, line in enumerate(lines, 1) if line.strip() == BEGIN]
    ends = [n for n, line in enumerate(lines, 1) if line.strip() == END]
    stray = sum(text.count(marker) for marker in (BEGIN, END)) - len(begins) - len(ends)
    if not begins and not ends and not stray:
        return None
    if len(begins) != 1 or len(ends) != 1 or stray or ends[0] < begins[0]:
        raise ValueError(f'needs exactly one {BEGIN} line followed by one {END} line')
    return begins[0] + 1, ends[0] - 1


def reachable(root):
    """Every file a reader reaches by following links from the root entry, and the broken routes on the way."""
    seen, broken, todo = set(), [], [root / 'AGENTS.md']
    while todo:
        path = todo.pop()
        if path in seen or not path.is_file():
            continue
        seen.add(path)
        if path.suffix != '.md':
            continue
        for number, target in links(path):
            dest = (path.parent / target).resolve()
            if not dest.exists():
                broken.append(f'ERROR broken-route {path.relative_to(root)}:{number}: route to '
                              f'{(path.parent / target).resolve().relative_to(root.resolve())} does not resolve')
            elif dest.is_file():
                todo.append(dest)
    return {p.resolve() for p in seen}, broken


def entries(folder):
    return sorted(p.name for p in folder.iterdir() if p.name != 'INDEX.md' and not p.name.startswith('.'))


def named(index):
    """Top-level names an index links to, relative to its own folder."""
    return {target.split('/')[0] for _, target in links(index)}


def check(root):
    kind = profile(root)
    seen, errors = reachable(root)
    docs = sorted(p for p in root.rglob('*.md') if p.name in ('INDEX.md', 'CONTEXT.md', 'INVENTORY.md'))
    for doc in docs:
        rel = doc.relative_to(root)
        if doc.resolve() not in seen and not (doc.name == 'INDEX.md' and role(doc)[0] != 'authored'):
            errors.append(f'ERROR unreachable {rel}: no route from AGENTS.md reaches it')
        if doc.name == 'INVENTORY.md' or doc.name == 'INDEX.md':
            what, source = role(doc)
            if what == 'generated':
                try:
                    span = block(doc)
                except ValueError as exc:
                    errors.append(f'ERROR inventory-markers {rel}: {exc}')
                    continue
                listed = [t for n, t in links(doc) if span is None or span[0] <= n <= span[1]]
                expected = sorted(p.relative_to(doc.parent).as_posix() for p in doc.parent.glob(source) if p.is_file())
                if listed != expected:
                    errors.append(f'ERROR inventory-drift {rel}: lists {listed}, source has {expected}')
            elif what == 'undeclared' and doc.parent != root:
                for name in sorted(set(entries(doc.parent)) - named(doc)):
                    errors.append(f'ERROR index-misses {rel}: {name}')
    for missing in setup_plan(root):
        errors.append(f'ERROR missing {missing}: the {kind} layout requires it')
    return kind, errors


def setup_plan(root):
    """Files the profile requires that do not exist. The lean profile requires none beyond the root entry."""
    need = ['AGENTS.md']
    if profile(root) == 'full':
        need += ['INDEX.md', 'CONTEXT.md']
        need += [f'{d.name}/INDEX.md' for d in sorted(root.iterdir()) if d.is_dir() and not d.name.startswith('.')]
    return [n for n in need if not (root / n).exists()]


def remember(root, fact):
    """Memory off: the one routed file with a `## Facts` heading is the home. None or several is the person's call."""
    seen, _ = reachable(root)
    homes = sorted(p for p in seen if p.suffix == '.md' and FACTS.search(p.read_text(encoding='utf-8')))
    if len(homes) != 1:
        found = ', '.join(str(p.relative_to(root.resolve())) for p in homes) or 'none'
        print(f'ASK no single designated Facts home (found: {found}); nothing written')
        return 2
    home = homes[0]
    rel = home.relative_to(root.resolve())
    for p in root.rglob('*'):
        if p.is_file() and p.suffix in ('.md', '.txt') and fact in p.read_text(encoding='utf-8'):
            print(f'KEPT {fact!r} already lives in {p.relative_to(root)}; nothing written')
            return 0
    text = home.read_text(encoding='utf-8')
    home.write_text(text.rstrip('\n') + f'\n- {fact}\n', encoding='utf-8')
    print(f'WROTE {rel}')
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('root', type=Path)
    ap.add_argument('--setup', action='store_true', help='list the files setup would create; write nothing')
    ap.add_argument('--remember', metavar='FACT', help='memory off: store one operating fact in its designated home')
    args = ap.parse_args(argv)
    root = args.root.resolve()
    if args.remember:
        return remember(root, args.remember)
    if args.setup:
        plan = setup_plan(root)
        print(f'profile {profile(root)}: ' + (', '.join(f'would create {p}' for p in plan) if plan else 'nothing to create'))
        return 0
    kind, errors = check(root)
    for e in errors:
        print(e)
    print(f'{"FAIL" if errors else "PASS"} profile {kind}: {len(errors)} error(s)')
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())
