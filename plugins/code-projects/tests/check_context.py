#!/usr/bin/env python3
"""Reference check for code-projects:context and code-projects:memory on a fixture repository (T-1117, #308).

Standard library only, so it runs where the Context plugin is not installed. It models the rules the two skills state:

    check_context.py ROOT                 the routing check (`check:index`) for the repository's profile
    check_context.py ROOT --setup         list the files setup would create for that profile; writes nothing
    check_context.py ROOT --remember FACT memory off: append FACT to the one designated Facts home, once

Profile, one resolution for setup and the check. A folder's entry files (AGENTS.md, CLAUDE.md, CONTEXT.md) declare a
profile for that folder and its subtree when one sentence on one line affirms it with a closed form, "follows", "uses",
"adopts", or a subject (repository, repo, project, folder, package, tree, fixture) then "on", "for" or "in", followed
by "the lean repository profile" or "the full layout": `This repository follows the lean repository profile.` or
`Synthetic fixture for the full layout:`. Anything else is a mention and declares nothing: a negation or pointer before
the name (`Do not use the lean repository profile.`, `See ... for the lean repository profile.`), a bare preposition
(`required in the full layout`), text in quotes, backticks, code fences or a `>` quote. The root's declaration sets the
profile; with none, a root with an entry file (AGENTS.md, CLAUDE.md, CONTEXT.md, INDEX.md) is an existing layout kept
as it is (routes, reachability and inventories are checked; only the root AGENTS.md is required), and a root with none
is a new project on the full layout. A nearer folder's declaration owns its subtree
(full: that folder needs an INDEX.md; lean: it needs none) and is reported as an override; its siblings keep the root's
rule. Two different declarations for one folder are the person's decision. Nothing is ever migrated.

An INDEX.md declares its role on its first line (`<!-- index: authored -->` or
`<!-- index: generated; source: GLOB; ... -->`); an undeclared one is a generated contents list. A generated index
with `<!-- generated:begin -->` and `<!-- generated:end -->` lines owns only the rows between them (the block Context's
refresh_inventory.py rewrites); links outside it are authored routes, checked for reach but never counted as rows.
Without markers the whole document is the list. Either way the expected rows are the files GLOB matches, sorted.
Exit 0 pass, 1 a check failed, 2 a decision for the person (conflicting profile declarations for one folder, or an
ambiguous Facts home); nothing is written on 1 or 2.
"""
import argparse
import re
import sys
from pathlib import Path

LINK = re.compile(r'\]\(([^)\s]+)\)')
ROLE = re.compile(r'<!-- index: (authored|generated; source: (\S+);[^>]*) -->')
FACTS = re.compile(r'^## Facts\s*$', re.M)
BEGIN, END = '<!-- generated:begin -->', '<!-- generated:end -->'


ENTRY = ('AGENTS.md', 'CLAUDE.md', 'CONTEXT.md')
NAMES = {'lean repository profile': 'lean', 'full layout': 'full'}
LABEL = {'lean': 'lean repository profile', 'full': 'full layout'}
SUBJECT = r'(?:repository|repo|project|folder|package|subtree|tree|fixture)'
DECLARE = re.compile(r'\b(?:follows?|following|uses?|using|adopts?|' + SUBJECT + r'\s+(?:is\s+)?(?:on|for|in))\s+the\s+'
                     r'(lean repository profile|full layout)\b', re.I)
NEGATED = re.compile(r"\b(?:not|no|never|without|instead|rather|except|nor|avoids?)\b|n't\b", re.I)
MENTION = re.compile(r'\b(?:see|defined|defines|definition|describes?|described|examples?|e\.g)\b', re.I)
QUOTED = re.compile(r'"[^"\n]*"|\u201c[^\u201d\n]*\u201d|`[^`\n]*`')


class Resolution:
    """The profile for the root (lean, full or existing), the folder overrides and any conflicts."""

    def __init__(self, kind, scopes, overrides, conflicts):
        self.kind, self.scopes, self.overrides, self.conflicts = kind, scopes, overrides, conflicts

    def effective(self, folder):
        """The profile that governs a folder: its nearest declaring ancestor's, else the root's."""
        for f in (folder, *folder.parents):
            if f in self.scopes:
                return self.scopes[f][0]
        return self.kind


def declarations(folder, root):
    """(profile, path:line) for each affirmative declaration in a folder's entry files."""
    found = []
    for name in ENTRY:
        path = folder / name
        if not path.is_file():
            continue
        text = path.read_text(encoding='utf-8')
        text = re.sub(r'```.*?```', lambda m: '\n' * m.group(0).count('\n'), text, flags=re.S)
        for number, line in enumerate(text.splitlines(), 1):
            if line.lstrip().startswith('>'):
                continue
            for sentence in re.split(r'(?<=[.!?:;])\s+', QUOTED.sub('', line)):
                for m in DECLARE.finditer(sentence):
                    if NEGATED.search(sentence[:m.start()]) or MENTION.search(sentence[:m.start()]):
                        continue
                    found.append((NAMES[m.group(1).lower()], f'{path.relative_to(root).as_posix()}:{number}'))
    return found


def folders(root):
    return [d for d in sorted(root.rglob('*')) if d.is_dir()
            and not any(p.startswith('.') or p == 'node_modules' for p in d.relative_to(root).parts)]


def resolve(root):
    scopes, conflicts = {}, []
    for folder in [root, *folders(root)]:
        found = declarations(folder, root)
        if len({kind for kind, _ in found}) > 1:
            conflicts.append((folder, found))
        elif found:
            scopes[folder] = found[0]
    if root in scopes:
        kind = scopes[root][0]
    else:
        kind = 'existing' if any((root / name).is_file() for name in (*ENTRY, 'INDEX.md')) else 'full'
    res = Resolution(kind, scopes, [], conflicts)
    for folder in sorted(f for f in scopes if f != root):
        if scopes[folder][0] != res.effective(folder.parent):
            res.overrides.append((folder, *scopes[folder]))
    return res


def report(root, res):
    """Print the decision or the overrides; True when the person must decide first."""
    for folder, found in res.conflicts:
        scope = f'{folder.relative_to(root).as_posix()}/' if folder != root else 'the root'
        named = '; '.join(f'{LABEL[kind]} at {where}' for kind, where in found)
        print(f'ASK conflicting profile declarations for {scope}: {named}. Keep one declaration for that folder and '
              f'rerun; nothing written')
    for folder, kind, where in res.overrides:
        print(f'NOTE override {folder.relative_to(root).as_posix()}/: {LABEL[kind]} ({where}); '
              f'the rest of the tree keeps its own rule')
    return bool(res.conflicts)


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


def check(root, res=None):
    res = res or resolve(root)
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
    for missing in setup_plan(root, res):
        root_entry = missing == 'AGENTS.md' and res.kind != 'full'
        why = 'every profile routes from it' if root_entry else 'the full layout requires it'
        errors.append(f'ERROR missing {missing}: {why}')
    return res.kind, errors


def setup_plan(root, res=None):
    """Files the resolved rules require that do not exist. Lean and an existing layout require none beyond the root
    entry; the full layout adds the root INDEX.md and CONTEXT.md and an INDEX.md per top-level folder it governs; a
    nested full override adds an INDEX.md to its own folder."""
    res = res or resolve(root)
    need = ['AGENTS.md']
    if res.kind == 'full':
        need += ['INDEX.md', 'CONTEXT.md']
        need += [f'{d.name}/INDEX.md' for d in sorted(root.iterdir())
                 if d.is_dir() and not d.name.startswith('.') and res.effective(d) == 'full']
    need += [f'{f.relative_to(root).as_posix()}/INDEX.md' for f, kind, _ in res.overrides if kind == 'full']
    return [n for n in dict.fromkeys(need) if not (root / n).exists()]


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
    res = resolve(root)
    if report(root, res):
        return 2
    if args.setup:
        plan = setup_plan(root, res)
        print(f'profile {res.kind}: ' + (', '.join(f'would create {p}' for p in plan) if plan else 'nothing to create'))
        return 0
    kind, errors = check(root, res)
    for e in errors:
        print(e)
    print(f'{"FAIL" if errors else "PASS"} profile {kind}: {len(errors)} error(s)')
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())
