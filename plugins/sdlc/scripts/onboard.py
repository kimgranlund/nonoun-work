#!/usr/bin/env python3
"""Onboard a repository to SDLC: entry files, docs layout, and check mode.

Usage: onboard.py ask [--git-init]                       print the question about the three modes with a suggestion, or say why there is none
       onboard.py start [--mode M] [--preview | --dry-run | --yes] [--replace-agent]   set the repository up in one run
       onboard.py mode M [--replace-agent]               switch to mode M: live, hybrid or factory
       onboard.py setup [--dry-run] [--force] [--init [--local] [--mode M]]   refresh the managed blocks (--init: create them)
       onboard.py check                                  report the state of every managed file
       onboard.py migrate-context [--dry-run | --apply] [--rewrite-refs] [--path P]...   move a repo to the typed folder files
       onboard.py remove [--yes] [--force]               take out what setup added (a dry run without --yes)
       onboard.py move-state [--apply | --finish]        move a project out of the tracked .sdlc/ folder (a dry run without --apply)
       onboard.py selftest                               run the gates on temp fixtures (its own help names how to run one)

Design: docs/specs/repo-onboarding/design.md. Standard library only; runs on Python 3.9.
The .sdlc layout is read through a function-local import of the sibling tickets.py, and the root
block names the resolved roadmap, notes, and archive paths (.sdlc/roadmap.md, .sdlc/notes.md, .sdlc/archive/, or
.sdlc/tickets/roadmap.md, .sdlc/notes/notes.md, .sdlc/work/archive/ with `layout: topics`, or
docs/work/ROADMAP.md, docs/work/NOTES.md, docs/work/archive/ with `work_root: docs/work`), the ticket root, and
the lane root from the sibling wtroot.py (`<bare parent>/lanes/` in a bare clone).

setup refreshes the managed blocks a file already holds and changes nothing else; it lists on
stderr each file --init would create or append a block to. setup --init also creates missing
entry files and docs/layout.md and appends a block to an unmanaged entry file, and declares
the chosen mode in .claude/settings.json (--local: .claude/settings.local.json) only when --mode or the managed block names one, unless
either settings file already names an agent; other keys and malformed JSON are left untouched, and under
Codex (_codex) it writes no settings and says so on stderr. A --mode that cannot be applied, because of that agent, a malformed settings
file, Codex or a root block that cannot follow, is exit 1 with nothing written and the command that helps (T-1400). A first setup as live is
light (T-1401): the root pair and the session agent, no docs/ and no ticket folder, until the first ticket or another mode (_light, grow).
In a typed repo the root block's Work records section
follows the session mode (T-1183): the agent a settings file names (sdlc:live or sdlc:hybrid; any other agent
gives factory), else --mode with --init outside Codex or the existing block; factory keeps the template 6 block byte for byte. In a new repo (tickets.new_repo) with no
project settings, setup --init adds the settings block to the root AGENTS.md with `work_root: docs/tickets`, and the blocks name
docs/tickets/ (T-0857, T-1337; .sdlc/config when AGENTS.md is a symbolic link). The settings belong to the project: a settings block
or .sdlc/config that is there is never changed, --force included, and check warns when the block holds over SETTINGS_SIZE bytes.
setup --dry-run prints a unified diff of every change on stdout and nothing else, and writes
nothing. setup writes the same changes; --force also replaces a managed block or the root AGENTS.md routes block edited
by hand, which setup without it, --yes included, reports and leaves unchanged.
Folder contracts (T-0920, docs/specs/repo-onboarding/icm-layout.md): a repo whose docs/layout.md declares
`## Folder contracts` with `- CONTEXT.md` is declared and gets the v2 template set (the root block links
docs/CONTEXT.md, and each docs/ hub or working folder gets a CONTEXT.md with no CLAUDE.md stub beside it); an undeclared
repo gets the v1 set, the 1.0.21 files byte for byte. setup --init declares a new repo in the docs/layout.md it creates;
a repo already set up with the v1 set (docs/AGENTS.md, or a v1 root block) gets the undeclared layout instead.
check writes nothing, prints `<label> <path>` per file, and exits 1 unless every entry file is
current and docs/layout.md is present; its session-agent line (current, other, malformed, missing; current
names the mode on stderr as `agent: mode <mode> in <path>`) is required for hybrid outside Codex. In a typed repo stderr also
names the root block's mode as `block: mode <mode> in AGENTS.md` and adds a `differs from the declared agent's mode` line on a mismatch. Reports (malformed, newer, edited, skipped symbolic
links, size targets) go to stderr. Outside a Git work tree, or on a docs/layout.md parse error,
both commands print the reason to stderr, exit 1, and write nothing. In an undeclared repo check also prints
`legacy layout: onboard.py migrate-context --dry-run shows the move` on stderr, exit status unchanged.
migrate-context (T-0921, icm-layout.md Upgrade path steps 3 to 6) moves each docs/ folder's AGENTS.md + CLAUDE.md
pair to a CONTEXT.md. Without --apply it prints the plan per folder (source pair, target, carried bytes and their
hash, case-folded collisions, every referrer of a removed path) and the minimum plugin version, and writes nothing.
--apply runs per folder, deepest first: copy (the text outside the old sdlc block verbatim, a block of another
writer such as sdlc-lite included, then a fresh v2 block; a folder setup renders no block for keeps its old one),
verify (the copy on disk carries the same bytes and links every old target, else it stops with both files kept and
exits 1), remove (CLAUDE.md only when it is just the @AGENTS.md stub, else only its import line, then AGENTS.md).
T-0996 (icm-layout.md, Typed folder files, Migration) carries a v1 or v2 repo on to the typed set in the same run:
each docs/ CONTEXT.md Contents block moves to a new INDEX.md (docs/CONTEXT.md also gives CONTRIBUTING.md its Adding a
document text), the CONTEXT.md keeping its text outside the block byte for byte, written only after the move
verifies; the text outside the .sdlc/AGENTS.md block (and .sdlc/tickets/AGENTS.md) is carried verbatim above the
<root>/CONTEXT.md block unless it is already there (an AGENTS.md path in it whose file is gone and whose sibling
CONTEXT.md exists reads as that CONTEXT.md), verified, then the forwarder and its stub are removed; the generated
mailbox, mailbox stage, .sdlc/supervisor/ and v1 topics .sdlc/work/ and .sdlc/notes/ pairs go once their CONTEXT.md exists. Last, on every --apply,
--rewrite-refs rewrites referrers in Markdown outside managed blocks, docs/layout.md gets `## Folder contracts` /
`- CONTEXT.md` and `## Typed folder files`, tickets.write_router regenerates .sdlc/CONTEXT.md and
.sdlc/INSTRUCTIONS.md, the managed blocks are refreshed (the root block becomes typed), the missing typed docs/
files are created, and the routes block is refreshed. A rerun after an interrupted run resumes, and a rerun after a
whole run writes nothing. Never touched: frozen paths unless --path names the folder, report evidence folders unless
--path names one (the dry run prints each with its --path command), work record folders, closed ticket folders, handoffs and .sdlc/runtime/.

remove (T-1062) strips the sdlc managed block and the root AGENTS.md routes block from the files setup manages and
deletes a file left with only whitespace; a malformed block, or one edited by hand without --force, is reported and
its file left unchanged (exit 1). It is a dry run unless --yes, and never touches ticket folders, docs/layout.md, the settings block of
AGENTS.md (it says so, T-1337), .sdlc/config, the settings files or ignored paths.

move-state (T-1339) takes a project with a work_root: and typed folder files out of the tracked .sdlc/: the settings go into the block of
the root AGENTS.md word for word, gate-ledger.jsonl, by-hand.md and the hand-written lines of the guidance files into the ticket folder,
and the generated guidance goes. .gitignore gets one line for the folder, for a checkout that merges the move before a command has
written there. A `plugin_min:` line alone stays in .sdlc/config, so that an older version, which would find no settings and go on without
its protections, refuses; --finish removes it. Without --apply it prints each move and writes nothing. It refuses while a lane, a run or an
unread message is open (the lane it runs in is the move, with its own runs), names what it does not know and leaves that, touches no ignored
file, and a run that stopped is started again. It stages what it writes and removes, and commits nothing.

ask, start and mode (T-1400) are what a person meets, through the skill or onboard.sh. start plans what setup --init plans, for a session agent
that is not set yet or is one of sdlc, asks once unless --yes (no answer is a no), writes all files or none (_write_together: new texts and
copies of the old ones lie ready first; an error, Ctrl-C, a kill or a closed terminal puts the old state back, only a kill -9 between two
renames does not, and the same command then finishes), runs check and says what is set. mode does that for the session agent and the root
block alone, and names open tickets and lanes. A session agent that is not from sdlc is replaced only with --replace-agent.

Importable from the same scripts/ dir: LayoutError, Layout, parse_layout, frozen_match,
scan_lines, has_import, find_block, digest, decide, ROWS, plan, run_setup, run_check.
"""
import argparse
import collections
import contextlib
import difflib
import functools
import hashlib
import io
import json
import itertools
import os
import posixpath
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import textwrap
import time

import roots  # same scripts/ dir: where the project settings are (T-1336)

HOMES = '## Homes'
FROZEN = '## Frozen paths'
SECTIONS = (HOMES, FROZEN)
KINDS = '## Kinds'
DECIDE = '## Decide'
LEGACY = '## Legacy'
LEVELS = '## Levels'
GRANDFATHERED = '## Grandfathered'
CAPS = '## Caps'
FOLDER_CONTRACTS = '## Folder contracts'
OPTIONAL_SECTIONS = (KINDS, DECIDE, LEGACY, LEVELS, GRANDFATHERED, CAPS, FOLDER_CONTRACTS)
DOC_KINDS = ('work', 'specs', 'planning', 'decisions', 'designs', 'goals', 'kpi', 'references', 'guides', 'reports', 'assets', 'archive', 'other')
KIND_COLUMNS = ('id', 'kind', 'holds', 'not', 'why', 'writer', 'form', 'life', 'entry', 'read', 'owner')
KIND_REQUIRED = ('id', 'kind', 'holds', 'not', 'why', 'form', 'read')

LIST_LINE = re.compile(r'^\s*[-*+]')
HEADING = re.compile(r'^\s{0,3}(#{1,6})(?:\s|$)')
TICKED = r'`([^`]+)`'
HOME_FORM = re.compile(r'^\s*[-*+]\s+`([^`]*/)`(?:\s+takes\s+(' + TICKED + r'(?:\s*,\s*' + TICKED + r')*))?\s*$')
FROZEN_FORM = re.compile(r'^\s*[-*+]\s+' + TICKED + r'\s*$')
DECIDE_FORM = re.compile(r'^\s*(\d+)\.\s+(.*\?)\s+yes\s*->\s*`([^`]+)`\s*$')
LEVEL_FORM = re.compile(r'^\s*[-*+]\s+`([A-Z]+-\d+[a-z]?)`\s+(error|warning)\s*$')
CAP_FORM = re.compile(r'^\s*[-*+]\s+`([A-Z]+-\d+[a-z]?)`\s+(\d+)\s*$')
OTHERWISE_FORM = re.compile(r'^\s*otherwise\s*->\s*`([^`]+)`\s*$')
TABLE_SPLIT = re.compile(r'(?<!\\)\|')
SEPARATOR_CELL = re.compile(r'^:?-{3,}:?$')
SETTINGS_PATH = '.claude/settings.json'
LOCAL_SETTINGS_PATH = '.claude/settings.local.json'
FACTORY = 'sdlc:factory'
MODES = {'factory': FACTORY, 'hybrid': 'sdlc:hybrid', 'live': 'sdlc:live'}
CODEX_AGENT_NOTE = 'agent: Codex has no session-agent setting; nothing written'
# T-1400: the one place of the question and its three answers; the skill and onboard.sh show what `ask` prints.
QUESTION = 'How do you want to work in this repository?'
MODE_TEXT = (
    ('live', 'You and the session do the work together, one thing after the other.'),
    ('hybrid', 'Small things you do together at once; big ones run in the background.'),
    ('factory', 'Factory makes tiny corrections at once and uses a ticket for every other change.'),
)
# T-1401: the rules of the suggestion, the only ones: the first row whose test holds for the Facts wins. mode None is the mode of the text.
RECENT_DAYS = 90
Facts = collections.namedtuple('Facts', 'mode tickets authors tests remote')
Facts.__doc__ = ('What suggest reads. mode: the mode the text in the root AGENTS.md was written for, or None. tickets: whether there is one. '
                 'authors: how many people wrote the commits of the last RECENT_DAYS days. tests, remote: whether there are any.')
SUGGESTIONS = (
    (None, lambda f: f.mode, 'the text in AGENTS.md is already for that mode'),
    ('factory', lambda f: f.tickets, 'there are tickets here already'),
    ('factory', lambda f: f.authors > 2 and f.tests and f.remote,
     '{authors} people worked here in the last %d days, and there are tests and a remote' % RECENT_DAYS),
    ('hybrid', lambda f: f.authors > 1, '{authors} people worked here in the last %d days' % RECENT_DAYS),
    ('live', lambda f: True, 'nothing here points to another mode'),
)
TEST_FILE = re.compile(r'(^|/)(tests?|__tests__|spec)/|(^|/)test_|[._-](test|spec)\.')
FENCE_OPEN = re.compile(r'^ {0,3}(`{3,}|~{3,})(.*)$')

Layout = collections.namedtuple('Layout', 'homes frozen kinds decide legacy levels grandfathered caps contracts typed',
                                defaults=({}, (), [], {}, [], {}, (), False))
Layout.__doc__ = ('homes: dict of home path to a tuple of globs, in file order. frozen: list of patterns. '
                  'kinds: dict of row id to a dict of the eleven registry fields, in file order. '
                  'decide: tuple of (question, id) in order, ending with ("otherwise", id); empty without a '
                  '## Decide section. legacy: list of globs. levels: dict of rule id to the level its warnings '
                  'are raised to (## Levels). grandfathered: list of globs whose names keep their pre-numbering form '
                  '(## Grandfathered). caps: dict of rule id to the number it caps (## Caps, `D-14` 12). '
                  'contracts: the folder contract names ## Folder contracts lists (only CONTEXT.md is valid); a '
                  'layout listing CONTEXT.md is declared (T-0920). typed: the layout also declares typed folder files '
                  '(## Typed folder files, read by roots.typed_declared_text; T-0996).')


class LayoutError(Exception):
    """A layout file that the script must stop on. Carries the file path and a 1-based line."""

    def __init__(self, path, line, reason):
        self.path, self.line, self.reason = str(path), line, reason
        super().__init__('%s:%d: %s' % (self.path, line, reason))


class SetupError(Exception):
    """A repository state that setup and check stop on before writing anything."""


# ---------------------------------------------------------------- layout file

def _split_lines(text):
    lines = text.split('\n')
    if lines and lines[-1] == '':
        lines.pop()
    return [ln[:-1] if ln.endswith('\r') else ln for ln in lines]


def _parse_layout(path, skip=frozenset(), docs=True):
    """The parser. `skip` names rules to leave out; only the selftest's defective variants pass it."""
    with open(path, encoding='utf-8') as f:
        text = f.read()
    return _parse_layout_text(text, path, skip, docs)


def _cells(line):
    inner = line.strip()
    if not (inner.startswith('|') and inner.endswith('|') and len(inner) > 1):
        return None
    return [c.strip().replace('\\|', '|') for c in TABLE_SPLIT.split(inner[1:-1])]


def _parse_layout_text(text, path, skip=frozenset(), docs=True):
    """docs=False reads a layout for another tree (.sdlc): kinds are free text and the required
    ## Homes and ## Frozen paths sections and the home cross-check do not apply."""
    import roots  # function-local, as the other roots uses here
    homes, frozen, legacy, levels, grandfathered, caps, contracts = {}, [], [], {}, [], {}, []
    kinds, decide = {}, []
    otherwise = None
    state = {'header': False, 'sep': False}
    seen = {}
    section = None
    n = 0
    for n, (line, fenced) in enumerate(scan_lines(text), 1):
        if fenced:
            continue
        m = HEADING.match(line)
        if m:
            head = line.strip()
            if head in SECTIONS or head in OPTIONAL_SECTIONS:
                if head in seen and 'duplicate-heading' not in skip:
                    raise LayoutError(path, n, '%r appears twice (first at line %d)' % (head, seen[head]))
                seen.setdefault(head, n)
                section = head
            elif len(m.group(1)) <= 2:
                section = None
            continue
        if section == KINDS:
            if not line.strip():
                continue
            cells = _cells(line)
            if cells is None or len(cells) != len(KIND_COLUMNS):
                if 'kinds-form' in skip:
                    continue
                raise LayoutError(path, n, 'line under %r is not a table row of %d cells' % (KINDS, len(KIND_COLUMNS)))
            if not state['header']:
                if tuple(c.lower() for c in cells) != KIND_COLUMNS and 'kinds-form' not in skip:
                    raise LayoutError(path, n, 'header under %r must name %s' % (KINDS, ', '.join(KIND_COLUMNS)))
                state['header'] = True
                continue
            if not state['sep']:
                state['sep'] = True
                if all(SEPARATOR_CELL.match(c) for c in cells):
                    continue
                if 'kinds-form' not in skip:
                    raise LayoutError(path, n, 'the row after the header under %r must be a separator row' % KINDS)
            row = dict(zip(KIND_COLUMNS, cells))
            for col in KIND_REQUIRED:
                if row[col] in ('', '-') and 'kinds-form' not in skip:
                    raise LayoutError(path, n, 'row under %r has no value for required column %r' % (KINDS, col))
            rid = row['id'].strip('`')
            row['id'] = rid
            row['kind'] = row['kind'].strip('`')
            if rid in kinds and 'kinds-duplicate' not in skip:
                raise LayoutError(path, n, 'row id %r is listed twice under %r' % (rid, KINDS))
            if docs and row['kind'] not in DOC_KINDS and 'kind-unknown' not in skip:
                raise LayoutError(path, n, 'kind %r is not one of %s' % (row['kind'], ', '.join(DOC_KINDS)))
            kinds[rid] = row
            state.setdefault('lines', {})[rid] = n
            continue
        if section == DECIDE:
            if not line.strip():
                continue
            if otherwise is not None and 'decide-form' not in skip:
                raise LayoutError(path, n, 'line after the otherwise line under %r' % DECIDE)
            m = OTHERWISE_FORM.match(line)
            if m:
                otherwise = m.group(1)
                continue
            m = DECIDE_FORM.match(line)
            if not m:
                if 'decide-form' in skip:
                    continue
                raise LayoutError(path, n, 'line under %r is not `N. <question>? yes -> `id`` or `otherwise -> `id``' % DECIDE)
            if int(m.group(1)) != len(decide) + 1 and 'decide-form' not in skip:
                raise LayoutError(path, n, 'decide line is numbered %s, expected %d' % (m.group(1), len(decide) + 1))
            decide.append((m.group(2), m.group(3)))
            continue
        if section is None or not LIST_LINE.match(line):
            continue
        if section == LEVELS:
            m = LEVEL_FORM.match(line)
            if not m:
                if 'levels-form' in skip:
                    continue
                raise LayoutError(path, n, 'list line under %r is not `<rule>` error|warning' % LEVELS)
            levels[m.group(1)] = m.group(2)
            continue
        if section == FOLDER_CONTRACTS:
            if roots.contract_line_name(line) != CONTRACT and 'contracts-form' not in skip:
                raise LayoutError(path, n, 'list line under %r is not - %s' % (FOLDER_CONTRACTS, CONTRACT))
            continue
        if section == CAPS:
            m = CAP_FORM.match(line)
            if not m:
                if 'caps-form' in skip:
                    continue
                raise LayoutError(path, n, 'list line under %r is not `<rule>` <number>' % CAPS)
            caps[m.group(1)] = int(m.group(2))
            continue
        if section == HOMES:
            m = HOME_FORM.match(line)
            if not m:
                if 'form' in skip:
                    continue
                raise LayoutError(path, n, 'list line under %r is not `<home>/` [takes `<glob>`, ...]' % HOMES)
            home = m.group(1)
            globs = tuple(re.findall(TICKED, m.group(2))) if m.group(2) else ()
            if home in homes and 'duplicate-home' not in skip:
                raise LayoutError(path, n, 'home %r is listed twice' % home)
            homes[home] = globs
        else:
            m = FROZEN_FORM.match(line)
            if not m:
                if 'form' in skip and section == FROZEN:
                    continue
                if 'legacy-form' in skip and section in (LEGACY, GRANDFATHERED):
                    continue
                raise LayoutError(path, n, 'list line under %r is not one `<glob>`: write one backticked glob per '
                                           'line, such as - `docs/adr/**`' % section)
            {FROZEN: frozen, LEGACY: legacy, GRANDFATHERED: grandfathered}[section].append(m.group(1))
    if docs:
        for head in SECTIONS:
            if head not in seen:
                raise LayoutError(path, max(n, 1), 'section heading %r is missing' % head)
        if 'kinds-home' not in skip:
            for rid, ln in state.get('lines', {}).items():
                if rid not in homes:
                    raise LayoutError(path, ln, 'row id %r under %r is not a home listed under %r' % (rid, KINDS, HOMES))
    if DECIDE in seen and otherwise is None and 'decide-form' not in skip:
        raise LayoutError(path, max(n, 1), '%r has no otherwise line' % DECIDE)
    # the declaration is read by roots (T-0932), the one reader of the section, on the text outside code fences
    unfenced = '\n'.join(line for line, fenced in scan_lines(text) if not fenced)
    if roots.contracts_declared_text(unfenced):
        contracts.append(CONTRACT)
    return Layout(homes, frozen, kinds, tuple(decide) + ((('otherwise', otherwise),) if otherwise else ()), legacy,
                  levels, grandfathered, caps, tuple(contracts), roots.typed_declared_text(unfenced))


def parse_layout(path, docs=True):
    """Parse a layout file into Layout. Raises LayoutError with file and line.

    docs=True is docs/layout.md; docs=False is another tree's layout (.sdlc/layout.md)."""
    return _parse_layout(path, docs=docs)


def _glob_regex(pattern):
    out, i = [], 0
    while i < len(pattern):
        if pattern.startswith('**/', i):
            out.append('(?:.*/)?')
            i += 3
        elif pattern.startswith('**', i):
            out.append('.*')
            i += 2
        elif pattern[i] == '*':
            out.append('[^/]*')
            i += 1
        else:
            out.append(re.escape(pattern[i]))
            i += 1
    return ''.join(out)


def _norm(relpath):
    p = str(relpath).replace(os.sep, '/')
    while p.startswith('./'):
        p = p[2:]
    return p


def frozen_match(pattern, relpath):
    """True when relpath (relative to the repository root) is under the frozen pattern.

    A pattern ending in '/' matches everything under that folder. '*' matches within one path
    segment and '**' matches across segments.
    """
    pattern, relpath = _norm(pattern), _norm(relpath)
    if pattern.endswith('/'):
        rx = '^' + _glob_regex(pattern.rstrip('/')) + '(?:/.*)?$'
    else:
        rx = '^' + _glob_regex(pattern) + '$'
    return re.match(rx, relpath) is not None


def _frozen(patterns, relpath):
    """True when a frozen pattern matches relpath or a folder that holds it."""
    parts = _norm(relpath).split('/')
    paths = ['/'.join(parts[:i]) for i in range(1, len(parts) + 1)]
    return any(frozen_match(p, q) for p in patterns for q in paths)


# ---------------------------------------------------------------- entry files

def scan_lines(text):
    """Yield (line, in_fence) for each line. Fence lines themselves count as inside the fence.

    A fence opens with three or more backticks or tildes after at most three spaces, and closes
    with the same character repeated at least as often and nothing else on the line. An unclosed
    fence runs to the end of the text.
    """
    fence = None
    for line in _split_lines(text):
        if fence is None:
            m = FENCE_OPEN.match(line)
            if m and not (m.group(1)[0] == '`' and '`' in m.group(2)):
                fence = m.group(1)
                yield line, True
                continue
            yield line, False
        else:
            s = line.strip()
            indent = len(line) - len(line.lstrip(' '))
            if indent <= 3 and s and set(s) == {fence[0]} and len(s) >= len(fence):
                fence = None
            yield line, True


IMPORTS = ('@AGENTS.md', '@./AGENTS.md')


def _has_import(text, fences=True):
    for line, fenced in scan_lines(text):
        if fenced and fences:
            continue
        if line.rstrip() in IMPORTS:
            return True
    return False


def has_import(text):
    """True when a line outside any code fence, trailing whitespace removed, imports AGENTS.md."""
    return _has_import(text)


LINK = re.compile(r'\[[^\]]*\]\(<?([^)\s>]+)>?(?:\s+"[^"]*")?\)')
IMPORT_LINE = re.compile(r'^@(\S+)\s*$')


# A folder contract in the full ICM form (docs/specs/repo-onboarding/icm-layout.md). Read beside the legacy
# AGENTS.md and CLAUDE.md pair in any repo; setup writes one only in a declared repo (T-0920).
CONTRACT = 'CONTEXT.md'


def declared(layout):
    """True when the layout's ## Folder contracts lists CONTEXT.md: setup then renders the v2 folder-contract set."""
    return CONTRACT in layout.contracts


def _entry_paths(root, contracts=True):
    r = subprocess.run(['git', '-C', root, 'ls-files', '-z'], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    paths = [p.decode('utf-8', 'surrogateescape') for p in r.stdout.split(b'\0')]
    names = ('AGENTS.md', 'CLAUDE.md') + ((CONTRACT,) + TYPED_EXTRA if contracts else ())
    return sorted(p for p in paths if p.rsplit('/', 1)[-1] in names and os.path.isfile(os.path.join(root, p)))


def _targets(text, links=True):
    for line, fenced in scan_lines(text):
        if fenced:
            continue
        m = IMPORT_LINE.match(line)
        if m:
            yield m.group(1)
        if links:
            for m in LINK.finditer(re.sub(r'`[^`]*`', '', line)):
                yield m.group(1)


def resolve_entries(root, check_import=True, check_links=True, contracts=True):
    """Problem lines for tracked entry files: an AGENTS.md without a CLAUDE.md importing it, and a link or
    @import that names no file. A CONTEXT.md needs no sibling, and an AGENTS.md beside one needs no CLAUDE.md
    (setup plans no pair there). The keyword switches exist only for the selftest's defective variants."""
    problems = []
    tracked = _entry_paths(root, contracts)
    for path in tracked:
        folder = path.rsplit('/', 1)[0] if '/' in path else ''
        name = path.rsplit('/', 1)[-1]
        beside = contracts and os.path.isfile(os.path.join(root, *(folder.split('/') if folder else []), CONTRACT))
        if name == 'AGENTS.md' and check_import and not beside:
            sibling = (folder + '/' if folder else '') + 'CLAUDE.md'
            full = os.path.join(root, *sibling.split('/'))
            if not os.path.isfile(full) or not has_import(_read(full)):
                problems.append('no-import %s' % sibling)
        if not check_links:
            continue
        for target in _targets(_read(os.path.join(root, *path.split('/')))):
            if re.match(r'^([a-zA-Z][a-zA-Z0-9+.-]*:|#|/|~)', target):
                continue
            rel = target.split('#', 1)[0].split('?', 1)[0]
            if rel and not os.path.exists(os.path.normpath(os.path.join(root, folder, rel))):
                problems.append('broken-link %s: %s' % (path, target))
    return problems


# ---------------------------------------------------------------- templates

# Template sets (T-0920). v1 is the 1.0.21 set, frozen: an undeclared repo renders it byte for byte, the root CLAUDE.md
# stub is v1 in every repo, and tickets.py stamps its router blocks with it. v2 is the folder-contract set a declared
# repo renders: the root block linking docs/CONTEXT.md and the CONTEXT.md shapes. A later change bumps only its set.
TEMPLATE_VERSION = 1
CONTRACT_VERSION = 2
TYPED_VERSION = 7  # T-1338: v7 names the ticket skill and no path into the plugin or .sdlc/ in the root block; T-1254: v6 puts lanes in <repo>.wt/ and adds the probe rule; T-0996: the typed folder-file set (docs/specs/repo-onboarding/icm-layout.md, Typed folder files); T-1060: v4 adds the precedence line to the root block; T-1163: v5 adds the talk block; T-1183 adds live and hybrid Work records at v5 (ROOT_MODE_TEMPLATES)

TEMPLATE_START = '<!-- sdlc:managed:start v<N> sha256:<H> -->'
START_MARKER = '<!-- sdlc:managed:start v%d sha256:%s -->'
END_MARKER = '<!-- sdlc:managed:end -->'
START_PREFIX = '<!-- sdlc:managed:start'
END_PREFIX = '<!-- sdlc:managed:end'
START_RE = re.compile(r'<!-- sdlc:managed:start v([0-9]+) sha256:([0-9a-f]{12}) -->\Z')

# The template texts are copied byte for byte from the design's Templates section.
ROOT_DOCS_LINE = 'Read [the docs entry](docs/AGENTS.md) before adding or moving a document.'
ROOT_CONTRACT_LINE = 'Read [the docs contract](docs/CONTEXT.md) before adding or moving a document.'
ROOT_AGENTS_TEMPLATE = """\
# <repository folder name>

## What this repository is

## Shared rules

## Checks

<!-- sdlc:managed:start v<N> sha256:<H> -->
## Documents

Read [the docs entry](docs/AGENTS.md) before adding or moving a document.

Managed by SDLC onboard, template <N>.

## Work records

`.sdlc/` holds SDLC tickets and their task plans (plan docs under review go to `docs/planning/`); run records live in the git-ignored `.sdlc/runtime/tasks/<folder>/`, and a closed ticket keeps only its `handoff.md` with its `## Outcome`.

- Pick the lane first with `steps.py lane <task dir>` (in the plugin's `scripts/` folder): `solo` is the default for ticket levels L1 and L2, `/sdlc:fix` runs only when asked or when the lane script prints `fix`, and the full chain (`/sdlc:chain`) needs a stated reason (an L4 or L5 step, a merge step, or cross-cutting scope). Roles launch with `run.sh`. Do not spawn another plugin's builder, planner, or reviewer agent in their place.
- Worktrees: lanes live in `../<repo>.wt/` (`wtroot.py root`, in the plugin's `scripts/` folder). Lane open, the solo and verifier runs in a lane, land and close write `.git` or the lane tree outside the checkout, so under Codex run them with full access, not the `workspace-write` sandbox.
- Several hosts in one repo (Claude Code, Codex, Pi): one factory writes main; a worker writes only its locked lane, commits nothing, and runs `lanes.py ready` when done (the Lanes section of the plugin's `AGENTS.md`).
- Handoff files follow the `sdlc:handoff-format` skill.
- Tickets are created, closed, and archived through the `sdlc:ticket` skill.
- `.sdlc/roadmap.md` is generated. Do not edit it by hand.
- `.sdlc/messages/` is a local mailbox. Never commit it; a `.gitignore` line for it is advised.
- Do not move or rewrite a finished run record. Write no loose file at the top of `.sdlc/` or the project root: notes go to `.sdlc/notes.md`, an answer to another agent goes by `messages.py send`. The `.sdlc/AGENTS.md` Folder layout lists what may sit at the top; `tickets.py check` warns on anything else and `tickets.py tidy` moves it into `.sdlc/archive/`.
<!-- sdlc:managed:end -->
"""

CLAUDE_TEMPLATE = """\
<!-- sdlc:managed:start v<N> sha256:<H> -->
@AGENTS.md
<!-- sdlc:managed:end -->
"""

DOCS_AGENTS_TEMPLATE = """\
<!-- sdlc:managed:start v<N> sha256:<H> -->
# Documents

Pick one home from the table, then read one file. Placement effect unproven; see the docs-schema design.

| Home | Holds | Never holds |
|---|---|---|
| `work/` | Ticket and task folders, the generated `ROADMAP.md` and `NOTES.md` | Designs and plans under review -> `planning/` |
| `specs/` | What the system is and must do; edited in place | Proposals, dated evidence, steps |
| `planning/` | Proposals, roadmaps, plans under review (`status:`) | What exists today |
| `decisions/` | One numbered decision per file, immutable once accepted | Narrative design |
| `designs/` | Ratified grill designs, one file per round, write-once; `supersedes:` names the design a re-grill replaces | Edits to a ratified design, single decisions -> `decisions/` |
| `goals/` | One intended outcome per file (`G-NNN`): owner, status, the KPIs that show it is met | Change plans, tickets, result values |
| `kpi/` | One measure per file (`K-NNN`): command, unit, target, the goals it serves | Values over time, thresholds nobody can run |
| `references/` | Lookup tables, listings, glossaries | Procedures, opinions |
| `guides/` | How-to and operating procedures | Lookup tables, design |
| `reports/` | Dated evidence: runs, reviews, audits, releases | Instructions, living specs |
| `assets/` | Non-Markdown files cited by a document | Markdown |
| `archive/` | Superseded or retired documents | Live documents |
| `other/` | Unsorted inbox with `owner:` and `review-by:` | Anything with a clear home |

## Which home

The first line that matches wins.

1. A ticket or task record, or the generated roadmap or notes file: `work/`.
2. Picture, diagram source or data file: `assets/`.
3. Evidence of something that happened on a date: `reports/`.
4. One choice with its reasons: `decisions/`.
5. A proposal, roadmap or plan under review: `planning/`.
6. An outcome to steer toward, with an owner and a status: `goals/`.
7. A measure with a command that runs it, a unit and a target: `kpi/`.
8. Steps a person follows: `guides/`.
9. A table, listing or glossary you look things up in: `references/`.
10. A ratified design from a grill round, kept write-once: `designs/`.
11. What the system is or must do: `specs/`.
12. Retired or superseded: `archive/`.
13. None of the above, or unsure: `other/`.

## Adding a document

1. Pick the home above; [the layout](layout.md) lists any extra homes.
2. Name it lowercase kebab-case; reports lead with `YYYY-MM-DD-`. A home whose `## Kinds` form in [the layout](layout.md) is numbered (such as `NNNN-slug.md`) takes the next number from `docs_check.py next docs/<home>`, or by hand: read the highest existing number and held ref, then run `git update-ref refs/sdlc/doc-ids/<home>/<NNNN> "$(printf 'docs/<home>/<NNNN>\\n' | git hash-object -w --stdin)" ""`, which is create-only.
3. When its folder has an `AGENTS.md`, add a link to it there, outside the generated managed block, since a hand edit inside the block fails its stamp. When the folder has none, the onboard setup lists it in the Contents of `docs/AGENTS.md`.
4. Put dated evidence in its own file under `reports/`. Do not add it to an entry file.
5. Find the document's type in `specs/doc-standards/README.md`, when this repository has it, and follow the card its row names.

## Contents

<a link to README.md when it exists>
<one link per topic: to its entry, or to its single document>
<one line per home that exists: a link to its README.md, or the folder name>
<one link per loose document>
<!-- sdlc:managed:end -->
"""

LAYOUT_V1 = """\
# Layout

Any other folder directly under `docs/` is a topic. It holds the designs, specifications, and decisions for one concept.

## Homes

- `work/`
- `specs/`
- `planning/`
- `decisions/`
- `designs/`
- `goals/`
- `kpi/`
- `references/`
- `guides/`
- `reports/`
- `assets/`
- `archive/`
- `other/`

## Kinds

| id | kind | holds | not | why | writer | form | life | entry | read | owner |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `work/` | work | ticket and task folders, the generated `ROADMAP.md` and `NOTES.md` | designs and plans under review -> `planning/` | work records next to the docs they change | `tickets.py` | `NNNN-slug/handoff.md`, `ROADMAP.md`, `NOTES.md` | close dot-renames in place | - | running or closing a ticket | `tickets.py` |
| `specs/` | specs | what the system is and must do | plans -> `planning/` | one place to trust | people | kebab-case | supersede to `archive/` | - | defining the system | `docs_check.py` |
| `planning/` | planning | proposals and plans under review | built facts -> `specs/` | decisions need a place | people | `status:` front matter | accept, then `archive/` | - | deciding or scheduling | `docs_check.py` |
| `decisions/` | decisions | one numbered decision per file | narrative -> `specs/` | reasons outlive people | people | `NNNN-slug.md`, `status:` | supersede | - | asking why | `docs_check.py` |
| `designs/` | designs | ratified grill designs, one file per round | edits in place -> a new file with `supersedes:` | a design stays as ratified | grill | kebab-case, `supersedes:` | write-once; a re-grill adds a new file | - | asking what a design settled | `docs_check.py` |
| `goals/` | goals | one intended outcome per file | change plans -> `planning/` | steering needs a record | people | `NNN-slug.md`, `status:` | achieve or drop, then `archive/` | - | steering the work | `docs_check.py` |
| `kpi/` | kpi | one measure per file | values over time -> `reports/` | a number needs a command | people | `NNN-slug.md`, `measure:` | edit in place | - | measuring an outcome | `docs_check.py` |
| `references/` | references | lookup tables and listings | steps -> `guides/` | fast lookup | people | kebab-case | edit in place | - | looking something up | `docs_check.py` |
| `guides/` | guides | procedures a person follows | tables -> `references/` | do, not explain | people | kebab-case | edit in place | - | doing a task | `docs_check.py` |
| `reports/` | reports | dated evidence | steps -> `guides/` | evidence stays fixed | people | `YYYY-MM-DD-slug.md` | immutable | - | checking what was verified | `docs_check.py` |
| `assets/` | assets | non-Markdown files cited by a document | Markdown -> its home | keep prose clean | people | kebab-case | with its citer | - | opening a cited file | `docs_check.py` |
| `archive/` | archive | superseded or retired documents | live documents -> their home | history without noise | people | `status:`, `superseded-by:` | keep | - | researching history | `docs_check.py` |
| `other/` | other | unsorted documents | anything with a home -> that home | a visible backlog | anyone | `owner:`, `review-by:` | review-by date | - | sorting the inbox | `docs_check.py` |

## Decide

1. Is it a ticket or task record, or the generated roadmap or notes file? yes -> `work/`
2. Is it a picture, diagram source or data file? yes -> `assets/`
3. Is it evidence of something that happened on a date? yes -> `reports/`
4. Is it one choice with its reasons and alternatives? yes -> `decisions/`
5. Is it a proposal, roadmap or plan under review? yes -> `planning/`
6. Is it an outcome to steer toward, with an owner and a status? yes -> `goals/`
7. Is it a measure with a command that runs it, a unit and a target? yes -> `kpi/`
8. Is it steps a person follows? yes -> `guides/`
9. Is it a table, listing or glossary you look things up in? yes -> `references/`
10. Is it a ratified design from a grill round, kept write-once? yes -> `designs/`
11. Does it describe what the system is or must do? yes -> `specs/`
12. Is it retired or superseded? yes -> `archive/`
otherwise -> `other/`

## Frozen paths

- `docs/reports/`

## Legacy
"""

# The v2 layout: the 1.0.21 layout (LAYOUT_V1, frozen) declaring folder contracts. Frozen too: a v2 repo keeps it.
CONTRACT_LAYOUT_TEMPLATE = LAYOUT_V1 + """\

## Folder contracts

- CONTEXT.md
"""

# The layout setup --init writes in a new repo (T-0996): the v2 layout declaring typed folder files as well.
LAYOUT_TEMPLATE = CONTRACT_LAYOUT_TEMPLATE + """\

## Typed folder files

- INDEX.md
- INSTRUCTIONS.md
- CONTRIBUTING.md
"""

TOPIC_AGENTS_TEMPLATE = """\
# <topic folder name>

Describe what this topic covers.

<!-- sdlc:managed:start v<N> sha256:<H> -->
## Contents

<a link to README.md when it exists, then one link per document>
<!-- sdlc:managed:end -->
"""

# The v2 folder-contract set (T-0920; shapes from docs/specs/repo-onboarding/icm-layout.md, CONTEXT.md shapes).
# The root block differs from v1 only in its docs line; docs/CONTEXT.md is the docs/AGENTS.md block with step 3
# naming the folder's CONTEXT.md. Starter text above each block is written once, on create.
ROOT_CONTEXT_TEMPLATE = (ROOT_AGENTS_TEMPLATE.replace(ROOT_DOCS_LINE, ROOT_CONTRACT_LINE)  # T-0930: the router moved
                         .replace('The `.sdlc/AGENTS.md` Folder layout', 'The `.sdlc/CONTEXT.md` Folder layout'))
DOCS_STEP3 = ('3. When its folder has an `AGENTS.md`, add a link to it there, outside the generated managed block, since a '
              'hand edit inside the block fails its stamp. When the folder has none, the onboard setup lists it in the '
              'Contents of `docs/AGENTS.md`.')
CONTRACT_STEP3 = ('3. When its folder has a `CONTEXT.md`, add a link to it there, outside the generated managed block, since '
                  'a hand edit inside the block fails its stamp. When the folder has none, the onboard setup lists it in '
                  'the Contents of `docs/CONTEXT.md`.')
DOCS_CONTEXT_TEMPLATE = DOCS_AGENTS_TEMPLATE.replace(DOCS_STEP3, CONTRACT_STEP3)

HUB_STARTER = 'Say what this folder holds and what it never holds.'
HUB_CONTEXT_TEMPLATE = """\
# <folder name>

Say what this folder holds and what it never holds.

<!-- sdlc:managed:start v<N> sha256:<H> -->
## Contents

<a link to README.md when it exists, then one link per document>
<!-- sdlc:managed:end -->
"""

WORKING_CONTEXT_TEMPLATE = """\
# <folder name>

One job: say in one sentence the subject these documents specify.

## Reads

- Name the contracts a change here follows, as paths.

## Writes

- Name the documents that belong here and their naming, and where other documents go.

## Check

- `python3 <plugin-root>/scripts/docs_check.py`

<!-- sdlc:managed:start v<N> sha256:<H> -->
## Contents

<a link to README.md when it exists, then one link per document>
<!-- sdlc:managed:end -->
"""

# The typed set (T-0996): TYPED_VERSION blocks. The root block has its own Work records section (T-1338). docs/CONTEXT.md is the v2 docs block without its Adding a document and
# Contents sections, which move to docs/CONTRIBUTING.md and docs/INDEX.md. A hub or working folder gets a create-only
# CONTEXT.md (the starter text above the v2 block, no block) and an INDEX.md holding its Contents block.
# T-1060: the v4 typed root block adds one precedence sentence after the "Managed by" line; v1 and v2 stay as frozen.
PRECEDENCE_SENTENCE = "Where this block and the repository's own guidance differ, the repository's guidance wins."
# T-1163: the v5 typed root block ends with the main session's talk rules. The lines between the sdlc:talk markers are a
# byte-for-byte copy of the block in output-styles/sdlc-feed.md; check.py item 62 fails on any difference, so a style
# edit lands here too, with a TYPED_VERSION bump. The scope sentence sits outside the markers: role reports, handoffs
# and files keep their own formats.
TALK_SECTION = """\

## How the main session talks

These rules cover the main session's chat with the user only, never role reports, handoffs or files.

<!-- sdlc:talk:start -->
1. Open with the result or the next action. The first line is the answer.
2. Report status in one or two lines: what happened, what still runs, what is the user's. "Nothing to do until <X> reports." is a complete status. One status line per item.
3. Anchor a line with one emoji, first on the line, followed by the item and the reason. Use it once per line, never alone, never mid-sentence, never as decoration, at most 8 anchored lines per reply. The closed set: 🟢 done, 🟡 attention, 🔴 blocked, ⏳ waiting, 👉 next action, ❓ decision, 🔁 retry, 🏆 win, 🚀 shipped, 🔀 merged, 🎫 filed, 🧹 cleaned, ⚠️ likely problem, 🛑 stopped by a rule, 🐛 defect, 🔑 needs your authorization, 📊 metric, 💰 cost, ⏱️ time, 🧪 experiment.
4. Put each decision for the user in one AskUserQuestion call: 2 to 4 options, recommendation first. Never offer options as prose.
5. Write one fact per sentence, at most 20 words, with ids and paths in backticks. Mark anything unchecked [U].
6. Give numbers with units and a source. Write "unverified" for a check that did not run.
7. Results of roles and checks live in files. Give the path and at most three bullets from it; never paste a result.
8. Number the steps the user must do. Keep each paragraph to three lines or fewer.
9. Write without em dashes, preamble, recaps, closing offers, or bold labels that restate the sentence after them.
10. When the user asks for analysis or a design, answer first, then give the full reasoning under headers.
11. Name exactly one next action when work remains, doable in under two minutes, on the last line after 👉.
12. Never narrate what you are about to do, what you wait on beyond one line, or what you are not doing.
<!-- sdlc:talk:end -->
"""
TALK_BLOCK = TALK_SECTION[TALK_SECTION.index('<!-- sdlc:talk:start -->'):]
PROBE_RULE = ('Before making a branch or worktree run `lanes.py probe <name>`: stay in a checkout the host made, reuse only a lane of '
              'the same task and owner, and report a blocker instead of choosing another folder. ')  # T-1254, typed set only
# T-1338: from v7 the Work records section is a text of its own. It names the skills for the procedures, and no path into the plugin or
# into .sdlc/: the plugin's folder differs per host and version, and .sdlc/ is not in git. The `.sdlc/` paths below are placeholders that
# render_templates replaces with the project's own.
WORK_RECORDS = """\
## Work records

`.sdlc/` holds SDLC tickets and their task plans (plan docs under review go to `docs/planning/`). A closed ticket keeps only its `handoff.md` with its `## Outcome`; run records stay on the machine, outside git.

- Tickets are created, claimed, closed, and archived through the `sdlc:ticket` skill. Handoff files follow the `sdlc:handoff-format` skill.
- Pick the lane first with `steps.py lane <task dir>`. It prints `solo`, `lean`, or `full`. L1 and L2 default to `solo`. Run `/sdlc:fix` in Claude Code or `$sdlc:fix` in Codex only when the user asks. The full chain (`/sdlc:chain` in Claude Code or `$sdlc:chain` in Codex) needs a stated reason (an L4 or L5 step, a merge step, or cross-cutting scope). Roles launch with `run.sh`. Do not spawn another plugin's builder, planner, or reviewer agent in their place.
- Worktrees: lanes live in `../<repo>.wt/`. """ + PROBE_RULE + """Lane open, the solo and verifier runs in a lane, land and close write `.git` or the lane tree outside the checkout, so under Codex run them with full access, not the `workspace-write` sandbox.
- Several hosts in one repo (Claude Code, Codex, Pi): one factory writes main; a worker writes only its locked lane, commits nothing, and runs `lanes.py ready` when done.
- `.sdlc/roadmap.md` is generated. Do not edit it by hand.
- Do not move or rewrite a finished run record. Write no loose file in the project root: notes go to `.sdlc/notes.md`, an answer to another agent goes by `messages.py send`.
"""
ROOT_TYPED_TEMPLATE = (ROOT_CONTEXT_TEMPLATE[:ROOT_CONTEXT_TEMPLATE.index('## Work records\n')]
                       .replace('Managed by SDLC onboard, template <N>.\n',
                                'Managed by SDLC onboard, template <N>.\n\n' + PRECEDENCE_SENTENCE + '\n')
                       + WORK_RECORDS + TALK_SECTION + END_MARKER + '\n')
# T-1183: the typed root block's Work records section follows the session mode (session_mode): factory, no declared
# agent in a factory block and any other agent keep ROOT_TYPED_TEMPLATE byte for byte; live swaps the section for a short note plus the
# lines that still hold; hybrid adds one routing line. Both are cut from the factory text, so the path replacements in
# render_templates and the no-.sdlc filter apply to them unchanged; everything outside Work records stays the same.
# The template version stays TYPED_VERSION: a block of another mode differs in text, so setup reports it stale and
# refreshes it (row 6), while a version bump would give every factory repo a diff.
_WORK_FROM = ROOT_TYPED_TEMPLATE.index('## Work records\n')
_WORK_TO = ROOT_TYPED_TEMPLATE.index(TALK_SECTION)
_WORK_LINES = re.findall(r'[^\n]*\n', ROOT_TYPED_TEMPLATE[_WORK_FROM:_WORK_TO])
LIVE_NOTE = ('This repository runs in live mode (`sdlc:live`): the session does the work directly with the user. '
             'Tickets, handoffs, lanes and pipeline roles stay installed and run only when the user asks for one by '
             'name; then the `sdlc:ticket` skill applies as written.\n')
HYBRID_LINE = ('- This repository runs in hybrid mode (`sdlc:hybrid`): ticket level L1 and L2 asks are done live in the '
               'session; larger asks, background asks and changes to a path a ticket lists under `hash_bound:` go to a '
               'ticket and a solo lane with one independent verifier.\n')
LIVE_KEPT = ('- `.sdlc/roadmap.md`', '- Do not move')
ROOT_LIVE_TEMPLATE = (ROOT_TYPED_TEMPLATE[:_WORK_FROM] + '## Work records\n\n' + LIVE_NOTE + '\n'
                      + ''.join(ln for ln in _WORK_LINES if ln.startswith(LIVE_KEPT)) + ROOT_TYPED_TEMPLATE[_WORK_TO:])
ROOT_HYBRID_TEMPLATE = ROOT_TYPED_TEMPLATE.replace('- Pick the lane first', HYBRID_LINE + '- Pick the lane first', 1)
# T-1401: the block of a light setup, mode 'light' of build_model: no ticket folder and no docs/ files yet, so no line about them.
ROOT_LIGHT_TEMPLATE = (ROOT_TYPED_TEMPLATE[:ROOT_TYPED_TEMPLATE.index('## Documents\n')] + 'Managed by SDLC onboard, template <N>.\n\n'
                       + PRECEDENCE_SENTENCE + '\n\n## Work records\n\n' + LIVE_NOTE + '\n' + roots.LIGHT
                       + '\nThe first ticket makes them, and so does a switch to hybrid or factory.\n' + ROOT_TYPED_TEMPLATE[_WORK_TO:])
UNSET_PREFIX = 'No session mode has been chosen.'
UNSET_NOTE = (UNSET_PREFIX + ' Run `/sdlc:onboard` in Claude Code or `$sdlc:onboard` in Codex. '
              'Only Claude Code saves a session mode.\n')
ROOT_MODE_TEMPLATES = {'unset': ROOT_TYPED_TEMPLATE.replace('- Pick the lane first', UNSET_NOTE + '- Pick the lane first', 1),
                       'factory': ROOT_TYPED_TEMPLATE, 'hybrid': ROOT_HYBRID_TEMPLATE, 'live': ROOT_LIVE_TEMPLATE, 'light': ROOT_LIGHT_TEMPLATE}
BLOCK_MODE_RE = re.compile(r'^(?:- )?This repository runs in (live|hybrid) mode \(`sdlc:(?:live|hybrid)`\)', re.M)
ADDING = '## Adding a document\n'
CONTENTS = '## Contents\n'
_DOCS_ADDING = DOCS_CONTEXT_TEMPLATE[DOCS_CONTEXT_TEMPLATE.index(ADDING) + len(ADDING):DOCS_CONTEXT_TEMPLATE.index(CONTENTS)]
_DOCS_CONTENTS = DOCS_CONTEXT_TEMPLATE[DOCS_CONTEXT_TEMPLATE.index(CONTENTS):DOCS_CONTEXT_TEMPLATE.index(END_MARKER)]
TYPED_STEP1 = '1. Pick the home in [the docs contract](CONTEXT.md); [the layout](layout.md) lists any extra homes.'
TYPED_STEP3 = ('3. Never edit a folder\'s `INDEX.md` by hand: `onboard.py setup` generates it and lists the new document '
               'there. A description of the document belongs in the folder\'s `CONTEXT.md`.')
DOCS_TYPED_CONTEXT_TEMPLATE = DOCS_CONTEXT_TEMPLATE[:DOCS_CONTEXT_TEMPLATE.index(ADDING)].rstrip('\n') + '\n' + END_MARKER + '\n'
DOCS_CONTRIBUTING_TEMPLATE = (TEMPLATE_START + '\n# Adding a document\n' + _DOCS_ADDING
                              .replace('1. Pick the home above; [the layout](layout.md) lists any extra homes.', TYPED_STEP1)
                              .replace(CONTRACT_STEP3, TYPED_STEP3).rstrip('\n') + '\n' + END_MARKER + '\n')
DOCS_INDEX_TEMPLATE = TEMPLATE_START + '\n' + _DOCS_CONTENTS + END_MARKER + '\n'
FOLDER_INDEX_TEMPLATE = TEMPLATE_START + '\n' + CONTENTS + '\n<a link to README.md when it exists, then one link per document>\n' + END_MARKER + '\n'
TYPED_INDEX = 'INDEX.md'

PH_README = '<a link to README.md when it exists>'
PH_TOPICS = '<one link per topic: to its entry, or to its single document>'
PH_HOMES = '<one line per home that exists: a link to its README.md, or the folder name>'
PH_LOOSE = '<one link per loose document>'
PH_TOPIC_DOCS = '<a link to README.md when it exists, then one link per document>'

LAYOUT_PATH = 'docs/layout.md'
TYPED_EXTRA = ('INDEX.md', 'INSTRUCTIONS.md', 'CONTRIBUTING.md')  # roots.TYPED_FILES after CONTEXT.md (T-0996)
NOT_DOCUMENTS = ('AGENTS.md', 'CLAUDE.md', 'README.md', CONTRACT) + TYPED_EXTRA
MARKDOWN = ('.md', '.markdown')
ENTRY_THRESHOLD = 2
ROOT_SIZE_TARGET = 60
NESTED_SIZE_TARGET = 30
TOP_ENTRIES = ('docs/AGENTS.md', 'docs/' + CONTRACT)  # held to ROOT_SIZE_TARGET, as the root entry is

Template = collections.namedtuple('Template', 'before block after version create_only',
                                  defaults=(TEMPLATE_VERSION, False))
Template.__doc__ = ('One entry file: starter text before the block, the block text, starter text after it, and the '
                    'template set version its marker carries. create_only (T-0996): the file is `before` alone, written '
                    'once when missing and never changed after; it holds no managed block.')

Model = collections.namedtuple('Model',
                               'name topics homes loose readme nested roadmap notes archive tickets lanes work_home '
                               'contracts declared kept typed mode',
                               defaults=((), '.sdlc/roadmap.md', '.sdlc/notes.md', '.sdlc/archive/', '.sdlc/',
                                         '../<repo>.wt/', 'work/', frozenset(), False, frozenset(), False,
                                         'factory'))
Model.__doc__ = ('name: repository folder name. topics: list of Topic with one or more documents. '
                 'homes: list of Home that exist. loose: documents directly in docs/. '
                 'readme: docs/README.md exists. nested: list of Topic for a home, or a topic folder '
                 'under a home, that holds two or more documents (name is the path under docs/). '
                 'roadmap, notes: the resolved roadmap and notes paths relative to the root, posix form. '
                 'archive: the resolved tidy archive folder, the same form with a trailing slash. '
                 'tickets: the ticket root, the same form, or None with no .sdlc/ folder (the block then '
                 'keeps no .sdlc/ line). lanes: the lane root as the block names it. work_home: the docs home '
                 'the docs/AGENTS.md table names for tickets: work/, or the layout\'s kind work home when the '
                 'layout lists no work/ home (T-0857: tickets/ in a newly onboarded repo). '
                 'contracts: folders under docs/ (topic, home, or nested names) that hold a CONTEXT.md; a link to '
                 'such a folder\'s entry names its CONTEXT.md. declared: docs/layout.md declares folder contracts, so '
                 'the v2 set renders (T-0920). '
                 'kept: nested names whose entry a frozen path keeps setup from writing; a link names what exists. '
                 'typed: docs/layout.md declares typed folder files, so the typed set renders (T-0996). '
                 'mode: the session mode (a MODES key, session_mode) the typed root block\'s Work records section '
                 'renders for (T-1183); the v1 and v2 sets ignore it.')
NO_SDLC_LINE = 'SDLC tickets are not set up here: the repository has no `.sdlc/` folder.'
NO_SETTINGS_LINE = 'SDLC tickets are not set up here: the repository has no SDLC settings.'  # the typed root block (T-1338)
Topic = collections.namedtuple('Topic', 'name docs readme')
Home = collections.namedtuple('Home', 'path readme entry context', defaults=(False, False))
NESTED_LINK_CAP = 20


def _split_keep(text):
    """Split on LF only, keeping each line's ending. Aligned line for line with scan_lines."""
    return re.findall(r'[^\n]*\n|[^\n]+\Z', text)


def _split_template(text):
    lines = _split_keep(text)
    i = lines.index(TEMPLATE_START + '\n')
    j = lines.index(END_MARKER + '\n')
    return Template(''.join(lines[:i]), ''.join(lines[i + 1:j]), ''.join(lines[j + 1:]))


def _substitute(text, table):
    """Replace each whole placeholder line named in table with zero or more lines."""
    out = []
    for line in _split_keep(text):
        key = line[:-1] if line.endswith('\n') else line
        if key in table:
            out.extend(item + '\n' for item in table[key])
        else:
            out.append(line)
    return ''.join(out)


def _entry(model, folder):
    """The entry file a link to folder (a name under docs/) names: CONTEXT.md when one exists there, or in a declared
    repo when setup writes it (the folder is not kept); else AGENTS.md."""
    name = folder.rstrip('/')
    if model.typed and name not in model.kept:  # T-0996: a typed folder's contents live in its INDEX.md
        return folder + '/' + TYPED_INDEX
    contract = name in model.contracts or (model.declared and name not in model.kept)
    return folder + '/' + (CONTRACT if contract else 'AGENTS.md')


def _link(text, target):
    text = text.replace('\\', '\\\\').replace('[', '\\[').replace(']', '\\]')
    if any(c in target for c in ' ()<>'):
        target = '<%s>' % target.replace('<', '%3C').replace('>', '%3E')
    return '- [%s](%s)' % (text, target)


def digest(text):
    """First 12 hex characters of the SHA-256 of text, line endings normalized to LF."""
    data = text.replace('\r\n', '\n').encode('utf-8', 'surrogateescape')
    return hashlib.sha256(data).hexdigest()[:12]


def wrap_block(block, version=TEMPLATE_VERSION):
    """The managed region: start marker (version and hash of block), block, end marker."""
    return START_MARKER % (version, digest(block)) + '\n' + block + END_MARKER + '\n'


def _work_home(tickets):
    """T-0857: the docs home name holding the tickets when the ticket root is docs/<name>/ for a name other than
    work (work_root: docs/tickets gives tickets), else None; a docs/layout.md that setup creates names it in
    place of the work/ home, and docs/AGENTS.md follows the layout (Model.work_home)."""
    m = re.fullmatch(r'docs/([a-z0-9][a-z0-9-]*)/', tickets or '')
    return m.group(1) if m and m.group(1) != 'work' else None


def _rename_work_home(text, tickets):
    """The layout text with every `work/` home named `<name>/` when _work_home(tickets) gives one, else unchanged."""
    name = _work_home(tickets)
    return text.replace('`work/`', '`%s/`' % name) if name else text


def render_templates(model):
    """Every entry file for the model, in write order: relpath -> Template.

    An undeclared repo gets the v1 set, the 1.0.21 files: an AGENTS.md beside a CLAUDE.md stub in docs/ and in each
    folder with an entry. A declared repo (model.declared) gets the v2 folder-contract set: docs/CONTEXT.md, and a hub
    CONTEXT.md (it links a child contract) or a working one per folder, with no stub beside any. The root block is v2,
    linking docs/CONTEXT.md, in a declared repo only; the root CLAUDE.md stub is v1 in both.

    A typed repo (model.typed, T-0996) gets the typed set, every block TYPED_VERSION: the root block,
    docs/CONTEXT.md, docs/CONTRIBUTING.md and docs/INDEX.md, and per hub or working folder a
    create-only CONTEXT.md plus an INDEX.md holding its Contents; a child link names the child's INDEX.md."""
    typed = model.typed
    v2 = model.declared
    rv = TYPED_VERSION if typed else CONTRACT_VERSION if v2 else TEMPLATE_VERSION
    n = str(rv)
    out = collections.OrderedDict()
    t = _split_template(ROOT_MODE_TEMPLATES.get(model.mode, ROOT_TYPED_TEMPLATE) if typed
                        else ROOT_CONTEXT_TEMPLATE if v2 else ROOT_AGENTS_TEMPLATE)
    out['AGENTS.md'] = Template(t.before.replace('<repository folder name>', model.name),
                                t.block.replace('<N>', n).replace('.sdlc/roadmap.md', model.roadmap)
                                .replace('.sdlc/notes.md', model.notes).replace('.sdlc/archive/', model.archive)
                                .replace('`.sdlc/` holds', '`%s` holds' % (model.tickets or '.sdlc/'))
                                .replace('`../<repo>.wt/`', '`%s`' % model.lanes),
                                t.after, rv)
    if model.tickets is None:
        out['AGENTS.md'] = out['AGENTS.md']._replace(block=''.join(
            (NO_SETTINGS_LINE if typed else NO_SDLC_LINE) + '\n' if line.startswith('`') else line
            for line in _split_keep(out['AGENTS.md'].block) if line.startswith('`') or '.sdlc' not in line))
    stub = _split_template(CLAUDE_TEMPLATE)
    out['CLAUDE.md'] = stub
    topic_lines, home_lines, loose_lines = [], [], []
    for topic in model.topics:
        if len(topic.docs) >= ENTRY_THRESHOLD:
            topic_lines.append(_link(topic.name + '/', _entry(model, topic.name)))
        else:
            topic_lines.append(_link(topic.name + '/' + topic.docs[0], topic.name + '/' + topic.docs[0]))
    for home in model.homes:
        # A declared repo links a home's own CONTEXT.md even beside a README.md: a contract loads on neither host,
        # so its parent link is its only route. An undeclared repo keeps the 1.0.21 README link.
        if typed and home.context and not home.entry:  # T-1061: the route to a home's CONTEXT.md (docs_check D-19)
            home_lines.append(_link(home.path, home.path + CONTRACT))
        elif home.readme and not (v2 and home.entry):
            home_lines.append(_link(home.path, home.path + 'README.md'))
        elif home.entry:
            home_lines.append(_link(home.path, _entry(model, home.path.rstrip('/'))))
        else:
            home_lines.append('- `%s`' % home.path)
    for doc in model.loose:
        loose_lines.append(_link(doc, doc))
    name, version = (CONTRACT, CONTRACT_VERSION) if v2 else ('AGENTS.md', TEMPLATE_VERSION)
    contents = {PH_README: [_link('README.md', 'README.md')] if model.readme else [],
                PH_TOPICS: topic_lines, PH_HOMES: home_lines, PH_LOOSE: loose_lines}
    if typed:
        version = TYPED_VERSION
        for path, docs in (('docs/' + CONTRACT, DOCS_TYPED_CONTEXT_TEMPLATE),
                           ('docs/CONTRIBUTING.md', DOCS_CONTRIBUTING_TEMPLATE), ('docs/' + TYPED_INDEX, DOCS_INDEX_TEMPLATE)):
            t = _split_template(docs.replace('`work/`', '`%s`' % model.work_home))
            out[path] = Template(t.before, _substitute(t.block, contents), t.after, version)
    else:
        docs = DOCS_CONTEXT_TEMPLATE if v2 else DOCS_AGENTS_TEMPLATE
        t = _split_template(docs.replace('`work/`', '`%s`' % model.work_home))
        out['docs/' + name] = Template(t.before, _substitute(t.block, contents), t.after, version)
    if not v2:
        out['docs/CLAUDE.md'] = stub
    entry_tmpl = _split_template(WORKING_CONTEXT_TEMPLATE if v2 else TOPIC_AGENTS_TEMPLATE)
    hub_tmpl = _split_template(HUB_CONTEXT_TEMPLATE) if v2 else entry_tmpl

    def folder_entry(base, title, links, hub=False):
        if typed:
            starter = _split_template(HUB_CONTEXT_TEMPLATE if hub else WORKING_CONTEXT_TEMPLATE).before
            out[base + CONTRACT] = Template(starter.replace('<folder name>', title).rstrip('\n') + '\n', '', '', version,
                                            True)
            t = _split_template(FOLDER_INDEX_TEMPLATE)
            out[base + TYPED_INDEX] = Template(t.before, _substitute(t.block, {PH_TOPIC_DOCS: links}), t.after, version)
            return
        t = hub_tmpl if hub else entry_tmpl
        out[base + name] = Template(t.before.replace('<topic folder name>', title).replace('<folder name>', title),
                                    _substitute(t.block, {PH_TOPIC_DOCS: links}), t.after, version)
        if not v2:
            out[base + 'CLAUDE.md'] = stub

    for topic in model.topics:
        if len(topic.docs) < ENTRY_THRESHOLD:
            continue
        links = [_link('README.md', 'README.md')] if topic.readme else []
        links.extend(_link(doc, doc) for doc in topic.docs)
        folder_entry('docs/%s/' % topic.name, topic.name, links)
    entries = {t.name for t in model.nested}
    for topic in model.nested:
        links = [_link('README.md', 'README.md')] if topic.readme else []
        direct = [d for d in topic.docs if '/' not in d]
        subs = sorted({d.split('/', 1)[0] for d in topic.docs if '/' in d})
        children = [_link(sub + '/', _entry(model, topic.name + '/' + sub)[len(topic.name) + 1:])
                    for sub in subs if topic.name + '/' + sub in entries]
        links.extend(children)
        loose_subs = [d for d in topic.docs if '/' in d and topic.name + '/' + d.split('/', 1)[0] not in entries]
        shown = (direct + loose_subs)[:NESTED_LINK_CAP]
        links.extend(_link(doc, doc) for doc in shown)
        more = len(direct) + len(loose_subs) - len(shown)
        if more > 0:
            links.append('- and %d more documents in this folder' % more)
        folder_entry('docs/%s/' % topic.name, topic.name.rsplit('/', 1)[-1], links, hub=bool(children))
    return out


# ---------------------------------------------------------------- repository model

def repo_root(cwd=None):
    """`git rev-parse --show-toplevel` from cwd, or None outside a Git work tree."""
    try:
        r = subprocess.run(['git', 'rev-parse', '--show-toplevel'], cwd=cwd,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except OSError:
        return None
    top = r.stdout.decode('utf-8', 'surrogateescape').rstrip('\n')
    return top if r.returncode == 0 and top else None


def list_documents(root):
    """Tracked Markdown files that exist, other than entry files, README.md, and docs/layout.md."""
    try:
        r = subprocess.run(['git', '-C', root, 'ls-files', '-z'],
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except OSError as e:
        raise SetupError('git ls-files failed: %s' % e)
    if r.returncode:
        raise SetupError('git ls-files failed: %s' % r.stderr.decode('utf-8', 'replace').strip())
    docs = []
    for raw in r.stdout.split(b'\0'):
        path = raw.decode('utf-8', 'surrogateescape')
        if not path or not path.lower().endswith(MARKDOWN):
            continue
        if path.rsplit('/', 1)[-1] in NOT_DOCUMENTS or path == LAYOUT_PATH:
            continue
        if os.path.isfile(os.path.join(root, path)):
            docs.append(path)
    return sorted(docs)


def build_model(root, layout, documents, sdlc_config=None, planned=(), mode='factory'):
    """Topics, existing homes, and loose documents, per the design's Definitions. sdlc_config is the text
    .sdlc/config is about to get (T-0814); the .sdlc paths then come from it, not from disk. planned: paths setup is
    about to write (T-0996, the work root's CONTEXT.md); a home holding one counts as existing. mode: Model.mode."""
    homes = list(layout.homes)
    loose, topics = [], collections.OrderedDict()
    for path in documents:
        if not path.startswith('docs/'):
            continue
        rel = path[len('docs/'):]
        if '/' not in rel:
            loose.append(rel)
            continue
        name = rel.split('/', 1)[0]
        if name + '/' in layout.homes or any(rel.startswith(h) for h in homes):
            continue
        if _frozen(layout.frozen, 'docs/' + name):
            continue
        topics.setdefault(name, []).append(rel[len(name) + 1:])
    topic_list = [Topic(name, sorted(topics[name]),
                        os.path.isfile(os.path.join(root, 'docs', name, 'README.md')))
                  for name in sorted(topics)]
    nested = _nested_topics(root, layout, documents)
    # plan never writes a frozen home's entry, so Contents links one only when it already exists.
    contracts = frozenset(name for name in [t.name for t in topic_list] + [t.name for t in nested]
                          if os.path.isfile(os.path.join(root, 'docs', *name.split('/'), CONTRACT)))
    own = TYPED_INDEX if layout.typed else CONTRACT if declared(layout) else 'AGENTS.md'
    kept = frozenset(t.name for t in nested if _frozen(layout.frozen, 'docs/%s/%s' % (t.name, own)))
    entries = {t.name + '/' for t in nested if t.name not in kept
               or t.name in contracts or os.path.isfile(os.path.join(root, 'docs', t.name, 'AGENTS.md'))}
    home_list = [Home(h, os.path.isfile(os.path.join(root, 'docs', h, 'README.md')), h in entries,
                      os.path.isfile(os.path.join(root, 'docs', h, CONTRACT)) or 'docs/' + h + CONTRACT in planned)
                 for h in homes if os.path.isdir(os.path.join(root, 'docs', h))
                 or any(p.startswith('docs/' + h) for p in planned)]
    name = os.path.basename(os.path.normpath(root))
    work_home = 'work/' if 'work/' in layout.homes else next(
        (h for h in layout.homes if (layout.kinds.get(h) or {}).get('kind') == 'work'), 'work/')
    return Model(name, topic_list, home_list, sorted(loose),
                 os.path.isfile(os.path.join(root, 'docs', 'README.md')), nested, *_sdlc_paths(root, sdlc_config),
                 _lane_root(root), work_home, contracts, declared(layout), kept, layout.typed, mode)


def _sdlc_paths(root, config_text=None):
    """(roadmap, notes, archive, tickets) from .sdlc/config, or from config_text when given (the config setup is
    about to write), relative to root in posix form; archive is <work>/archive/, and archive and tickets end in a
    slash; tickets is None with no .sdlc/ folder and no config_text. A bad config is a SetupError."""
    import pathlib
    import roots
    import tickets  # function-local: tickets.py imports this module at its top level
    try:
        paths = roots.resolve(pathlib.Path(root, '.sdlc'), config_text)
        notes = tickets.notes_pattern(paths)
    except tickets.Fail as e:
        raise SetupError(str(e))
    rel = lambda p: pathlib.Path(os.path.relpath(str(p), root)).as_posix()
    tickets_root = (rel(paths.tickets) + '/' if config_text is not None or os.path.isdir(os.path.join(root, '.sdlc'))
                    or settings_file(root) else None)
    return rel(paths.roadmap), rel(notes), rel(paths.work / 'archive') + '/', tickets_root


def _lane_root(root):
    """The lane root as the block names it, from wtroot.root(): `../<repo>.wt/` for the default sibling
    root, `<bare parent>/<path>/` in a bare clone, else the path relative to the main checkout."""
    import pathlib
    import wtroot
    rel = lambda p, base: pathlib.Path(os.path.relpath(str(p), base)).as_posix() + '/'
    lanes = wtroot.root(root)
    bare = wtroot.bare_parent(root)
    if bare:
        return '<bare parent>/' + rel(lanes, bare)
    top = wtroot.main_top(root)
    if lanes is None or top is None or lanes == wtroot.default_root(top):
        return '../<repo>.wt/'
    return rel(lanes, top)


def _nested_topics(root, layout, documents):
    """Homes, and topic folders directly under a home, that hold ENTRY_THRESHOLD or more documents.

    Subfolders get an entry only under a home whose kind allows topics (specs, planning, references,
    guides, decisions); a report's evidence folder never does. The work home gets none: tickets.py writes its entry."""
    topic_kinds = ('specs', 'planning', 'references', 'guides', 'decisions')
    found = collections.OrderedDict()
    for home in layout.homes:
        key = home.rstrip('/')
        kind = layout.kinds[home]['kind'] if home in layout.kinds else (key if key in DOC_KINDS else None)
        if kind == 'work':
            continue
        prefix = 'docs/' + home
        inside = [d[len(prefix):] for d in documents if d.startswith(prefix)]
        if len(inside) >= ENTRY_THRESHOLD:
            found[key] = list(inside)
        if kind in topic_kinds:
            subs = {}
            for rel in inside:
                if '/' in rel:
                    subs.setdefault(rel.split('/', 1)[0], []).append(rel.split('/', 1)[1])
            for sub, docs in subs.items():
                if len(docs) >= ENTRY_THRESHOLD:
                    found[key + '/' + sub] = docs
    return [Topic(name, sorted(docs), os.path.isfile(os.path.join(root, 'docs', name, 'README.md')))
            for name, docs in found.items()]


# ---------------------------------------------------------------- managed blocks

Block = collections.namedtuple('Block', 'start end version digest text')
Block.__doc__ = 'start, end: 0-based marker line indexes. text: the bytes between them, LF-normalized.'
Found = collections.namedtuple('Found', 'status block reason')
Found.__doc__ = "status: 'none', 'malformed' (reason set), or 'block' (block set)."


def _find_block(text, fences=True, unclosed=True):
    """The parser. The keyword switches exist only for the selftest's defective variants."""
    marks = []
    for i, (raw, (_, fenced)) in enumerate(zip(_split_keep(text), scan_lines(text))):
        if fenced and fences:
            continue
        line = raw.rstrip()
        if line.startswith(START_PREFIX):
            marks.append(('start', i, line))
        elif line.startswith(END_PREFIX):
            marks.append(('end', i, line))
    if not marks:
        return Found('none', None, None)
    open_at, pairs = None, []
    for kind, i, line in marks:
        if kind == 'start':
            if open_at is not None:
                return Found('malformed', None, 'start marker at line %d has no end marker after it'
                             % (open_at[0] + 1))
            open_at = (i, line)
        else:
            if open_at is None:
                return Found('malformed', None, 'end marker at line %d has no start marker before it' % (i + 1))
            pairs.append((open_at, (i, line)))
            open_at = None
    if open_at is not None:
        if not unclosed and not pairs:
            return Found('none', None, None)
        return Found('malformed', None, 'start marker at line %d has no end marker after it' % (open_at[0] + 1))
    if len(pairs) > 1:
        return Found('malformed', None, 'the file has %d managed blocks' % len(pairs))
    (i, start), (j, end) = pairs[0]
    m = START_RE.match(start)
    if not m:
        return Found('malformed', None, 'start marker at line %d has no version and hash' % (i + 1))
    if end != END_MARKER:
        return Found('malformed', None, 'end marker at line %d is not exactly %s' % (j + 1, END_MARKER))
    body = ''.join(_split_keep(text)[i + 1:j]).replace('\r\n', '\n')
    return Found('block', Block(i, j, int(m.group(1)), m.group(2), body), None)


def find_block(text):
    """The file's managed block. Markers count only as whole lines outside any code fence."""
    return _find_block(text)


# ---------------------------------------------------------------- upsert table

State = collections.namedtuple('State', 'exists found import_only has_import template_block template_version',
                               defaults=(TEMPLATE_VERSION,))


def _row_missing(s):
    return not s.exists


def _row_malformed(s):
    return s.found.status == 'malformed'


def _row_newer(s):
    return s.found.status == 'block' and s.found.block.version > s.template_version


def _row_edited(s):
    return s.found.status == 'block' and digest(s.found.block.text) != s.found.block.digest


def _row_current(s):
    return s.found.status == 'block' and s.found.block.text == s.template_block


def _row_other_block(s):
    return s.found.status == 'block'


def _row_import_only(s):
    return s.found.status == 'none' and s.import_only and s.has_import


def _row_no_block(s):
    return True


# The upsert table, rows 1 to 8, in order. decide() takes the first row that matches.
ROWS = (
    (1, _row_missing),
    (2, _row_malformed),
    (3, _row_newer),
    (4, _row_edited),
    (5, _row_current),
    (6, _row_other_block),
    (7, _row_import_only),
    (8, _row_no_block),
)
ACTIONS = {1: 'create', 2: 'report', 3: 'report', 4: 'report', 5: 'none', 6: 'replace', 7: 'none', 8: 'append'}
LABELS = {1: 'missing', 2: 'malformed', 3: 'newer', 4: 'edited', 5: 'current', 6: 'stale', 7: 'current',
          8: 'unmanaged'}


def decide(state, rows=ROWS):
    """The upsert decision: the number of the first row whose state matches."""
    for row, matches in rows:
        if matches(state):
            return row
    raise AssertionError('no upsert row matched')


def is_refresh(c):
    """A change to a managed block the file already holds; setup without --init writes only these."""
    return c.old is not None and c.action == 'replace'


# The parts of the implementation that the selftest swaps for defective variants.
Change = collections.namedtuple('Change', 'path row action label old new notes')
Change.__doc__ = 'One file. row is None outside the upsert table. old/new are None when not read or not written.'


def _declare_agent(text, agent=FACTORY):
    """The settings text with agent as its first key; every other byte stays."""
    if text is None or not text.strip() or json.loads(text) == {}:
        return '{\n  "agent": "%s"\n}\n' % agent
    i = text.index('{') + 1
    return text[:i] + '\n  "agent": "%s",' % agent + text[i:]


def settings_change(root, local=False, mode=None, declare=_declare_agent):
    """The session-agent declaration as a Change (row None). label: current or other (the effective file,
    settings.local.json before settings.json, names one of the MODES agents or another agent), malformed, or
    missing. A missing declaration is planned for settings.json, or settings.local.json with local, naming
    the agent of mode (default _unset_mode). A kept agent's note says when an explicit mode did not apply."""
    found = _settings_files(root)
    for path, text, data in found:
        if isinstance(data, dict) and 'agent' in data:
            kept = 'agent: kept %s in %s' % (data['agent'], path)
            if mode is not None and data['agent'] != MODES[mode]:
                kept += '; --mode %s did not apply' % mode
            current = data['agent'] in MODES.values()
            return Change(path, None, 'none', 'current' if current else 'other', text, None, [kept])
    path, text, data = found[0] if local else found[1]
    if isinstance(data, ValueError):
        return Change(path, None, 'skip', 'malformed', text, None,
                      ['malformed %s: %s; left unchanged' % (path, data)])
    chosen = mode or _unset_mode(root)
    if chosen == 'unset':
        return Change(path, None, 'none', 'missing', text, None, [])
    return Change(path, None, 'create' if text is None else 'replace', 'missing', text, declare(text, MODES[chosen]), [])


def _unset_mode(root):
    """The managed text outlives the light marker when the first ticket adds the other files."""
    if roots.light(root):
        return 'live'
    full = os.path.join(root, ROUTES_PATH)
    if os.path.isfile(full):
        text = _read(full)
        found = find_block(text)
        if found.status == 'block' and PRECEDENCE_SENTENCE in found.block.text:
            return block_mode(text) or 'unset'
    return 'unset'


def _settings_files(root):
    """[(path, text, data)] of the two settings files, the one that wins first: text is None when the file is missing, and data is its JSON
    object, or a ValueError that says why it is none."""
    found = []
    for path in (LOCAL_SETTINGS_PATH, SETTINGS_PATH):
        full = os.path.join(root, *path.split('/'))
        text = _read(full) if os.path.isfile(full) else None
        data = None
        if text is not None:
            try:
                data = json.loads(text)
            except ValueError as e:
                data = e
            if not isinstance(data, (dict, ValueError)):
                data = ValueError('not a JSON object')
        found.append((path, text, data))
    return found


def session_mode(root, settings=settings_change, local=False, mode=None):
    """T-1183: the mode (a MODES key) the typed root block renders for: the mode the session-agent declaration names
    once this run is done. The effective settings file (settings.local.json before settings.json) wins: one of the
    MODES agents gives its mode, any other agent gives factory. With no declaration, mode (setup --init --mode, which
    then writes that agent; None outside --init and under Codex, which writes no settings) or _unset_mode, which a malformed
    settings file gives too."""
    agent = settings(root, local, mode)
    if agent.label in ('current', 'other'):
        named = json.loads(agent.old).get('agent')
        return next((m for m, a in MODES.items() if a == named), 'factory')
    if agent.label == 'missing' and mode is not None:
        return mode
    return _unset_mode(root)


def block_mode(text, find=None):
    """T-1183: the mode the root AGENTS.md text's managed block was rendered for (live, hybrid or factory), or None
    when it holds no well-formed block."""
    found = (find or find_block)(text) if text is not None else None
    if found is None or found.status != 'block':
        return None
    # The commands after the first sentence changed. Older blocks still have no mode.
    if UNSET_PREFIX in found.block.text:
        return None
    m = BLOCK_MODE_RE.search(found.block.text)
    return m.group(1) if m else 'factory'


SDLC_CONFIG_PATH = roots.config_file('.sdlc').as_posix()
SETTINGS_SIZE = 1500  # T-1337: bytes between the markers of the settings block, which every agent reads in every session
SETTINGS_HEADING = '## SDLC settings\n\n'  # inside the block, where a # line is no setting
ONBOARD_CONFIG_LINE = 'work_root: docs/tickets'  # T-0857: the setting a newly onboarded repo gets


def settings_file(root):
    """The file of the project settings relative to root, AGENTS.md or .sdlc/config, or None when there are none. A settings block that
    cannot be used is a SetupError."""
    import pathlib
    try:
        path = roots.settings_path(pathlib.Path(root, '.sdlc'))
    except roots.Broken as e:
        raise SetupError('settings: %s' % e)
    return pathlib.Path(os.path.relpath(str(path), root)).as_posix() if path.is_file() else None


def new_settings_file(root):
    """Where setup --init writes the first setting: the root AGENTS.md, or .sdlc/config when that is a symbolic link, which setup never
    writes through."""
    return SDLC_CONFIG_PATH if os.path.islink(os.path.join(root, ROUTES_PATH)) else ROUTES_PATH


def settings_block(text):
    return '%s\n%s%s\n' % (roots.SETTINGS_START, text, roots.SETTINGS_END)


def holds_settings(lines, start, end):
    """True when a marker of the settings block is among lines start to end, which something is about to replace or remove."""
    return any(roots.SETTINGS_MARK.match(line.strip()) for line in lines[start:end + 1])


def settings_size(root):
    """The warning of check about a settings block over SETTINGS_SIZE bytes, in a list."""
    if settings_file(root) != ROUTES_PATH:
        return []
    text = _read(os.path.join(root, ROUTES_PATH))
    start, end = roots.find_settings(text)
    size = len(''.join(text.splitlines(keepends=True)[start:end - 1]).encode('utf-8', 'surrogateescape'))
    return [] if size <= SETTINGS_SIZE else [
        'warning: %s: the settings block holds %d bytes, over the %d-byte target, and every agent reads it in every session; a pattern '
        'can stand for a list of files' % (ROUTES_PATH, size, SETTINGS_SIZE)]


KEPT_CONFIG_LINE = 'work_root: docs/work'  # T-0980: the config a new repo with its own docs/layout.md gets


def onboard_config_line(root):
    """T-0980: ONBOARD_CONFIG_LINE, except in a repo whose docs/layout.md already exists, parses and names no
    `tickets/` home: setup keeps that layout's `work/` home, so the line is KEPT_CONFIG_LINE and docs_check.py
    reports no D-1 or D-12 error for docs/tickets/."""
    full = os.path.join(root, 'docs', 'layout.md')
    if not os.path.isfile(full):
        return ONBOARD_CONFIG_LINE
    try:
        homes = parse_layout(full).homes
    except (LayoutError, UnicodeDecodeError):
        return ONBOARD_CONFIG_LINE
    return ONBOARD_CONFIG_LINE if 'tickets/' in homes else KEPT_CONFIG_LINE


def ticket_root_change(root):
    """T-0857 (was T-0814): the first settings as a Change of .sdlc/config (row None), which run_setup writes into the settings block
    (settings_append). With no settings in a new repo (tickets.new_repo: no ticket folder, no refs/sdlc/ids/ ref) they are planned as
    ONBOARD_CONFIG_LINE, label missing, so tickets live in docs/tickets/; existing settings are left alone, label present."""
    import pathlib
    import tickets  # function-local: tickets.py imports this module at its top level
    if settings_file(root) or not tickets.new_repo(pathlib.Path(root, '.sdlc')):
        return Change(SDLC_CONFIG_PATH, None, 'none', 'present', None, None, [])
    return Change(SDLC_CONFIG_PATH, None, 'create', 'missing', None, onboard_config_line(root) + '\n', [])


def settings_append(root, todo, config):
    """The Change that writes the first settings, config (ticket_root_change), into a new settings block at the end of the root AGENTS.md
    as todo leaves it; config itself when they go to .sdlc/config."""
    if new_settings_file(root) != ROUTES_PATH:
        return config
    full = os.path.join(root, ROUTES_PATH)
    entry = next((c for c in todo if c.path == ROUTES_PATH), None)
    text = entry.new if entry else _read(full) if os.path.isfile(full) else None
    region = settings_block(SETTINGS_HEADING + config.new)
    return Change(ROUTES_PATH, None, 'append', 'missing', text,
                  region if text is None else _append_region(text, ('\n' if text.strip() else '') + region), [])


def legacy_tree(root):
    """True when the repo was set up with the v1 set: docs/AGENTS.md exists, or the root AGENTS.md holds a v1
    managed block. plan() then reads a missing docs/layout.md as LAYOUT_V1, undeclared, so a refresh never moves a
    1.0.21 repo to folder contracts; only a new repo gets the declaring LAYOUT_TEMPLATE."""
    if os.path.isfile(os.path.join(root, 'docs', 'AGENTS.md')):
        return True
    full = os.path.join(root, 'AGENTS.md')
    if not os.path.isfile(full) or os.path.islink(full):
        return False
    found = find_block(_read(full))
    return found.status == 'block' and found.block.version == TEMPLATE_VERSION


LEGACY_HINT = 'legacy layout: onboard.py migrate-context --dry-run shows the move'


def legacy_hint(root):
    """[LEGACY_HINT] for check in an undeclared repo (T-0921, design Upgrade path step 2): docs/layout.md declares no
    folder contracts, or there is no layout and the repo was set up with the v1 set (legacy_tree). A declared repo, a
    new one, and a layout that does not parse (check reports that itself) get none."""
    full = os.path.join(root, 'docs', 'layout.md')
    if os.path.isfile(full):
        try:
            return [] if declared(parse_layout(full)) else [LEGACY_HINT]
        except (LayoutError, UnicodeDecodeError):
            return []
    return [LEGACY_HINT] if legacy_tree(root) else []


# ---------------------------------------------------------------- routes block (T-0996)

# The root AGENTS.md declares the typed files of each top-level routed folder between its own markers, apart from
# the managed block (docs/specs/repo-onboarding/icm-layout.md, Routes block). Source set: the typed files git lists
# (tracked or untracked, not ignored) under .sdlc/ and docs/, plus the files setup is about to write; .sdlc/runtime/,
# the per-checkout .sdlc/messages/ and .sdlc/supervisor/, and ticket and task folders are left out. A nested folder
# of the set is reached from its parent's CONTEXT.md or INDEX.md (route_parent; docs_check.py D-19), not the block
# (T-1061, v2).
ROUTES_PATH = 'AGENTS.md'
ROUTES_VERSION = 2
ROUTES_START = '<!-- sdlc:routes:start v%d sha256:%s -->'
ROUTES_START_PREFIX = '<!-- sdlc:routes:start'
ROUTES_END = '<!-- sdlc:routes:end -->'
ROUTES_HEADING = '## Folder routes'
ROUTE_USES = (('CONTEXT.md', 'first'), ('INDEX.md', 'to find a file'), ('INSTRUCTIONS.md', 'before working there'),
              ('CONTRIBUTING.md', 'before adding or changing a file there'))  # roots.TYPED_FILES order
ROUTE_SKIP = ('.sdlc/runtime/', '.sdlc/messages/', '.sdlc/supervisor/')
MAILBOX_ROUTE = '.sdlc/messages/CONTEXT.md'  # the fixed entry: declared whenever there are project settings, on disk or not
ROUTE_RECORD = re.compile(r'^\.?\d{4}-(?!\d{2}-\d{2}(?:-|$))')  # a ticket or task folder, open or closed; not a dated one


class RoutesChange(Change):
    """The routes block as a change to the root AGENTS.md, kept apart from that file's managed-block Change."""
    __slots__ = ()


def route_sources(paths):
    """The typed files among paths (posix, relative to the root) that the routes block declares, sorted. The one
    selector: render_routes and docs_check.py D-16 both use it."""
    names = dict(ROUTE_USES)
    out = set()
    for p in paths:
        parts = p.split('/')
        if (parts[0] not in ('.sdlc', 'docs') or p.startswith(ROUTE_SKIP) or parts[-1] not in names
                or any(ROUTE_RECORD.match(seg) for seg in parts[1:-1])):
            continue
        out.add(p)
    return sorted(out)


ROUTE_PARENT_FILES = ('CONTEXT.md', 'INDEX.md')  # the entry files that route a parent to its child folders


def route_parent(folder, files):
    """The nearest folder above folder (posix, relative to the root) that holds a CONTEXT.md or INDEX.md among files
    (route_sources output); None when there is none, so folder is a top-level routed folder (T-1061). Every folder
    under .sdlc/ has None: its parent's entry file is a block tickets.py generates, so the routes block keeps it."""
    if folder.startswith('.sdlc/'):
        return None
    parts = folder.split('/')
    for i in range(len(parts) - 1, 0, -1):
        above = '/'.join(parts[:i])
        if any(above + '/' + name in files for name in ROUTE_PARENT_FILES):
            return above
    return None


def route_top(files):
    """The files among files (route_sources output) whose folder has no route_parent: the ones the routes block
    links. render_routes and docs_check.py D-16 both use it; D-19 checks the rest are linked from their parent."""
    found = set(files)
    return [p for p in files if route_parent(p.rsplit('/', 1)[0], found) is None]


def _visible(root):
    """Files git lists in root, tracked or untracked and not ignored, that exist on disk."""
    r = subprocess.run(['git', '-C', root, 'ls-files', '-z', '-c', '-o', '--exclude-standard'],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    paths = {p.decode('utf-8', 'surrogateescape') for p in r.stdout.split(b'\0') if p}
    return [p for p in paths if os.path.isfile(os.path.join(root, *p.split('/')))]


def render_routes(root, planned=()):
    """The routes block (markers included) for root: one line per top-level folder (route_top) of route_sources over
    the git-visible files and planned (paths setup is about to write), sorted by path, naming the typed files there
    in roots.TYPED_FILES order, each link relative to the root. The fixed mailbox entry MAILBOX_ROUTE is added
    whenever there are project settings or they are planned, whether or not the mailbox is on disk, so a lane renders the same
    block; not when .sdlc/ holds nothing for git (roots.local_state, T-1338: the settings in the block set a work_root, as the first ones do)."""
    files = route_top(route_sources(set(_visible(root)) | set(planned)))
    if SDLC_CONFIG_PATH in planned:
        old = new_settings_file(root) != ROUTES_PATH
    else:
        old = settings_file(root) and not (settings_file(root) == ROUTES_PATH
                                           and roots.parse(roots.read_config(os.path.join(root, '.sdlc'))).work_root)
    if old:
        files.append(MAILBOX_ROUTE)
    lines = []
    for folder in sorted({p.rsplit('/', 1)[0] for p in files}):
        parts = ['[%s](%s/%s) %s' % (name, folder, name, use) for name, use in ROUTE_USES if folder + '/' + name in files]
        lines.append('- `%s/`: %s\n' % (folder, '; '.join(parts)))
    body = ROUTES_HEADING + '\n' + ('\n' + ''.join(lines) if lines else '')
    return ROUTES_START % (ROUTES_VERSION, digest(body)) + '\n' + body + ROUTES_END + '\n'


def _find_routes(text):
    """('none', None), ('malformed', reason) or ('block', (start, end)): the routes markers, whole lines outside
    code fences, as 0-based line indexes."""
    starts, ends = [], []
    for i, (line, fenced) in enumerate(scan_lines(text)):
        if fenced:
            continue
        if line.rstrip().startswith(ROUTES_START_PREFIX):
            starts.append(i)
        elif line.rstrip() == ROUTES_END:
            ends.append(i)
    if not starts and not ends:
        return 'none', None
    if len(starts) != 1 or len(ends) != 1 or ends[0] < starts[0]:
        return 'malformed', '%d start and %d end routes markers' % (len(starts), len(ends))
    return 'block', (starts[0], ends[0])


ROUTES_HASH = re.compile(r'sha256:([0-9a-f]{12}) -->\Z')


def routes_edited(lines, at):
    """True when the routes block at line indexes at (_find_routes) no longer matches the hash on its start marker, or
    the marker holds none: someone edited it by hand. A block whose route inputs changed still matches."""
    m = ROUTES_HASH.search(lines[at[0]].rstrip())
    return not m or digest(''.join(lines[at[0] + 1:at[1]])) != m.group(1)


def routes_links(text):
    """The link targets inside the routes block of text, in order; [] with no well-formed block. The hash is not
    checked: docs_check.py D-16 and D-17 read what the block says."""
    status, at = _find_routes(text or '')
    if status != 'block':
        return []
    lines = [line for line, fenced in scan_lines(text)][at[0] + 1:at[1]]
    return [m.group(1) for line in lines for m in LINK.finditer(line)]


def routes_change(root, text, planned=(), render=None, force=False, edited=routes_edited):
    """The routes block as a RoutesChange to text (the root AGENTS.md as this run leaves it; None when missing):
    create or append (label missing), replace (stale, or edited with force), none (current), or report (malformed, or
    edited by hand without force). edited exists only for the selftest's defective variant."""
    region = (render or render_routes)(root, planned)
    if text is None:
        return RoutesChange(ROUTES_PATH, None, 'create', 'missing', None, region, [])
    status, at = _find_routes(text)
    if status == 'malformed':
        return RoutesChange(ROUTES_PATH, None, 'report', 'malformed', text, text,
                            ['malformed %s routes block: %s; left unchanged' % (ROUTES_PATH, at)])
    if status == 'none':
        return RoutesChange(ROUTES_PATH, None, 'append', 'missing', text,
                            _append_region(text, ('\n' if text.strip() else '') + region), [])
    lines = _split_keep(text)
    if ''.join(lines[at[0]:at[1] + 1]).replace('\r\n', '\n') == region:
        return RoutesChange(ROUTES_PATH, None, 'none', 'current', text, None, [])
    label, notes = 'stale', []
    if edited(lines, at):
        label = 'edited'
        if not force:
            return RoutesChange(ROUTES_PATH, None, 'report', label, text, text,
                                ['edited %s routes block: edited by hand; left unchanged (onboard.py setup --force '
                                 'replaces it)' % ROUTES_PATH])
        notes = ['edited %s routes block: replaced a block edited by hand (--force)' % ROUTES_PATH]
    if holds_settings(lines, *at):
        return RoutesChange(ROUTES_PATH, None, 'report', label, text, text, ['kept %s routes block: %s' % (ROUTES_PATH, HOLDS_NOTE)])
    return RoutesChange(ROUTES_PATH, None, 'replace', label, text,
                        _replace_region(text, Block(at[0], at[1], None, None, None), region), notes)


def _routes_for(root, todo, render=None, force=False, edited=routes_edited):
    """The routes RoutesChange for a run that writes todo, or None outside a typed repo (the layout on disk, or the
    one todo creates) or when the root AGENTS.md is a symbolic link. It is chained on the AGENTS.md text todo leaves.
    force replaces a block edited by hand; only setup --force passes it."""
    import roots
    layout = next((c for c in todo if c.path == LAYOUT_PATH and c.new is not None), None)
    if layout is None and roots.light(root):  # T-1401: no folder to route to yet
        return None
    if not (roots.typed_declared_text(layout.new) if layout else roots.typed_declared(root)):
        return None
    full = os.path.join(root, ROUTES_PATH)
    entry = next((c for c in reversed(todo) if c.path == ROUTES_PATH and c.new is not None), None)  # the last: the settings come after the block
    if entry is None and os.path.islink(full):
        return None
    base = entry.new if entry else (_read(full) if os.path.isfile(full) else None)
    planned = [c.path for c in todo if c.old is None and c.new is not None]
    return routes_change(root, base, planned, render, force, edited)


def refresh_routes(root, err=None):
    """Create the routes block (appended at the end of the root AGENTS.md) or replace it when stale. A malformed block,
    or one edited by hand, is reported on err (default stderr) and left unchanged. A no-op outside a typed repo. True
    when it wrote."""
    c = _routes_for(root, [])
    for note in c.notes if c else ():
        (err or sys.stderr).write(note + '\n')
    if c is None or c.action not in ('create', 'append', 'replace') or not _changed(c):
        return False
    _write(root, ROUTES_PATH, c.new)
    return True


Impl = collections.namedtuple('Impl', 'render wrap rows find_block labels preflight refresh settings ticket_root '
                              'contracts legacy hint routes routes_edited',
                              defaults=(True, legacy_tree, legacy_hint, render_routes, routes_edited))
REAL = Impl(render_templates, wrap_block, ROWS, find_block, LABELS, True, is_refresh, settings_change,
            ticket_root_change)


def _read(full):
    with open(full, 'rb') as f:
        return f.read().decode('utf-8', 'surrogateescape')


def _write(root, path, text):
    full = os.path.join(root, *path.split('/'))
    folder = os.path.dirname(full)
    if not os.path.isdir(folder):
        os.makedirs(folder)
    with open(full, 'wb') as f:
        f.write(text.encode('utf-8', 'surrogateescape'))


def _newline(text):
    m = re.search(r'\r?\n', text)
    return m.group(0) if m else '\n'


def _replace_region(text, block, region):
    """Swap the marker lines and everything between them; bytes outside stay identical."""
    lines = _split_keep(text)
    nl = _newline(text)
    region = region.replace('\n', nl)
    if not lines[block.end].endswith('\n'):
        region = region[:-len(nl)]
    return ''.join(lines[:block.start]) + region + ''.join(lines[block.end + 1:])


def _append_region(text, region):
    """Row 8: existing bytes untouched; a newline ends an unterminated last line first."""
    nl = _newline(text)
    sep = nl if text and not text.endswith('\n') else ''
    return text + sep + region.replace('\n', nl)


def _preflight(root, relpath):
    parts = relpath.split('/')
    for i in range(1, len(parts)):
        folder = os.path.join(root, *parts[:i])
        if os.path.lexists(folder) and not os.path.isdir(folder):
            raise SetupError('%s exists and is not a folder, so %s cannot be written'
                             % ('/'.join(parts[:i]), relpath))
    full = os.path.join(root, *parts)
    if os.path.lexists(full) and not os.path.islink(full) and not os.path.isfile(full):
        raise SetupError('%s exists and is not a regular file' % relpath)


def _size_note(c, text, tops=TOP_ENTRIES, skip_routes=True):
    """Size target report for an entry file, or None. Only entry files have a row. The root entry and the docs/ entry
    (docs/AGENTS.md or docs/CONTEXT.md, tops) get ROOT_SIZE_TARGET, every other one NESTED_SIZE_TARGET. The generated
    routes block of the root entry (ROUTES_PATH), markers included, is not counted (T-1012): the target is for
    authored text."""
    if c.row is None or text is None:
        return None
    path = c.path
    lines = text.count('\n') + (1 if text and not text.endswith('\n') else 0)
    if skip_routes and path == ROUTES_PATH:
        kind, at = _find_routes(text)
        if kind == 'block':
            lines -= at[1] - at[0] + 1
    target = ROOT_SIZE_TARGET if '/' not in path or path in tops else NESTED_SIZE_TARGET
    if lines > target:
        return 'size %s: %d lines, over the %d-line target; not trimmed' % (path, lines, target)
    return None


HOLDS_NOTE = 'the settings block is inside the block, which is left unchanged; move the settings out of it first'  # T-1337


def _entry_change(root, path, tmpl, impl, force):
    full = os.path.join(root, *path.split('/'))
    if os.path.islink(full):
        return Change(path, None, 'skip', 'unmanaged', None, None,
                      ['skipped %s: symbolic link; left unchanged' % path])
    text = _read(full) if os.path.lexists(full) else None
    found = impl.find_block(text) if text is not None else Found('none', None, None)
    whole = tmpl.before + tmpl.block + tmpl.after
    state = State(text is not None, found, whole.strip() in IMPORTS,
                  text is not None and has_import(text), tmpl.block, tmpl.version)
    row = decide(state, impl.rows)
    action, notes, new = ACTIONS[row], [], text
    if row == 1:
        new = tmpl.before + impl.wrap(tmpl.block, tmpl.version) + tmpl.after
    elif row == 2:
        notes.append('malformed %s: %s; left unchanged' % (path, found.reason))
    elif row == 3:
        notes.append('newer %s: block is template v%d, this plugin writes v%d; left unchanged'
                     % (path, found.block.version, tmpl.version))
    elif row in (4, 6) and holds_settings(_split_keep(text), found.block.start, found.block.end):
        action = 'report'
        notes.append('kept %s: %s' % (path, HOLDS_NOTE))
    elif row == 4 and force:
        action, new = 'replace', _replace_region(text, found.block, impl.wrap(tmpl.block, tmpl.version))
        notes.append('edited %s: replaced a block edited by hand (--force)' % path)
    elif row == 4:
        notes.append('edited %s: the managed block was edited by hand; left unchanged '
                     '(--force replaces it)' % path)
    elif row == 6:
        new = _replace_region(text, found.block, impl.wrap(tmpl.block, tmpl.version))
    elif row == 8:
        new = _append_region(text, impl.wrap(tmpl.block, tmpl.version))
    return Change(path, row, action, impl.labels[row], text, new, notes)


def _create_change(root, path, tmpl):
    """A create-only file (T-0996): create when missing, present when it exists, never append."""
    if os.path.lexists(os.path.join(root, *path.split('/'))):
        return Change(path, None, 'none', 'present', None, None, [])
    return Change(path, None, 'create', 'missing', None, tmpl.before, [])


def _contract_for(root, path):
    """<folder>/CONTEXT.md when path is an AGENTS.md or CLAUDE.md under docs/ whose folder holds a CONTEXT.md."""
    folder, _, name = path.rpartition('/')
    if not (folder == 'docs' or folder.startswith('docs/')) or name not in ('AGENTS.md', 'CLAUDE.md'):
        return None
    return folder + '/' + CONTRACT if os.path.isfile(os.path.join(root, *folder.split('/'), CONTRACT)) else None


def _default_layout(root, impl, sdlc_config=None):
    """The docs/layout.md text plan creates when the file is missing: LAYOUT_V1 in a v1 repo, else LAYOUT_TEMPLATE,
    with the work home renamed to the ticket root."""
    default = LAYOUT_V1 if impl.legacy(root) else LAYOUT_TEMPLATE  # a new repo is declared; a v1 repo stays undeclared
    return _rename_work_home(default, _sdlc_paths(root, sdlc_config)[3])


def _has_tickets(root):
    """Whether there is a ticket, open or closed: in the ticket folder, or in the one that a first setup sets. A folder
    that cannot be read counts as one with tickets."""
    import pathlib
    import tickets  # function-local: tickets.py imports this module at its top level
    state = pathlib.Path(root, '.sdlc')
    try:
        places = [roots.resolve(state, text).tickets for text in (None, onboard_config_line(root) + '\n')]
    except roots.Fail as e:
        raise SetupError(str(e))
    try:
        return any(tickets.load(place) for place in places)
    except (OSError, ValueError):
        return True


def _light(root, mode, impl):
    """Whether setup gives root the light set (T-1401), which is the root pair alone: mode is live, nothing needs the other files yet, and
    this is the first setup or the root block is a light one. A repository that is set up with all files keeps them."""
    if mode != 'live' or os.path.lexists(os.path.join(root, *LAYOUT_PATH.split('/'))) or _has_tickets(root):
        return False
    if roots.light(root):
        return True
    full = os.path.join(root, ROUTES_PATH)
    if os.path.isfile(full) and impl.find_block(_read(full)).status != 'none' or impl.legacy(root) or os.path.islink(full):
        return False
    if settings_file(root) is None:
        return _changed(ticket_root_change(root))
    return settings_file(root) == ROUTES_PATH and bool(roots.parse(roots.read_config(os.path.join(root, '.sdlc'))).work_root)


def plan(root, impl=None, force=False, sdlc_config=None, planned=(), mode=None):
    """Every managed file's Change, computed before anything is written. sdlc_config and planned: see build_model.
    mode: the session mode the root block renders for; None reads it from the settings files (session_mode).

    Raises LayoutError on a bad docs/layout.md and SetupError on a path that cannot be written.
    """
    impl = impl or REAL
    layout_full = os.path.join(root, 'docs', 'layout.md')
    layout_text = _default_layout(root, impl, sdlc_config)
    if os.path.isfile(layout_full):
        try:
            layout = parse_layout(layout_full)
        except UnicodeDecodeError as e:
            raise LayoutError(layout_full, e.object[:e.start].count(b'\n') + 1, 'not valid UTF-8')
    else:
        layout = _parse_layout_text(layout_text, LAYOUT_PATH)
    if mode is None:
        mode = session_mode(root, impl.settings)
    light = _light(root, mode, impl)
    model = build_model(root, layout, list_documents(root), sdlc_config, planned, 'light' if light else mode)
    targets = [(p, t) for p, t in impl.render(model).items() if not _frozen(layout.frozen, p) and not (light and '/' in p)]
    present = []
    if impl.contracts:  # dual-read: a docs/ folder holding a CONTEXT.md plans no pair and is present
        for p, _ in targets:
            c = _contract_for(root, p)
            if c and c not in present:
                present.append(c)
        targets = [(p, t) for p, t in targets if not _contract_for(root, p)]
    with_layout = not light and not _frozen(layout.frozen, LAYOUT_PATH)
    if impl.preflight:
        for path in [p for p, _ in targets] + ([LAYOUT_PATH] if with_layout else []):
            _preflight(root, path)
    changes = [_create_change(root, p, t) if t.create_only else _entry_change(root, p, t, impl, force) for p, t in targets]
    changes.extend(Change(p, None, 'none', 'present', None, None, []) for p in present)
    if with_layout:
        if os.path.lexists(layout_full):
            changes.append(Change(LAYOUT_PATH, None, 'none', 'present', None, None, []))
        else:
            changes.append(Change(LAYOUT_PATH, None, 'create', 'missing', None, layout_text, []))
    return changes


def _changed(c):
    return c.new is not None and c.new != c.old


def _diff(path, old, new):
    a = _split_keep(old) if old is not None else []
    lines = difflib.unified_diff(a, _split_keep(new), '/dev/null' if old is None else 'a/' + path, 'b/' + path)
    return ''.join(ln if ln.endswith('\n') else ln + '\n\\ No newline at end of file\n' for ln in lines)


def _plan_or_report(root, impl, force, err, sdlc_config=None, planned=(), mode=None):
    try:
        return plan(root, impl, force, sdlc_config, planned, mode)
    except LayoutError as e:
        err.write('%s:%d: %s\n' % (LAYOUT_PATH, e.line, e.reason))
    except (SetupError, OSError) as e:
        err.write('onboard.py: %s\n' % e)
    return None


def _sdlc_changes(root, impl, sdlc_config=None, existing=False):
    """T-0996: in a typed repo that has, or is getting, project settings, the .sdlc/ router files, the work root's entry
    and the mailbox entry files that are missing, as create Changes sorted by path; [] otherwise. Their text comes
    from the code path tickets.py roadmap runs (tickets.write_router, then messages.write_entries), run in a scratch
    git repository that holds this run's docs/layout.md and settings, over this repo's ticket list. So --dry-run
    shows them, and the docs set and the routes block are planned with them before anything is written. A file
    already there is left to tickets.py roadmap; existing (remove, T-1062) lists it too. A bad config or ticket root is
    a SetupError."""
    import pathlib
    import roots
    import tickets  # function-local: tickets.py imports this module at its top level
    import messages
    where = settings_file(root)
    config_text = _read(os.path.join(root, *where.split('/'))) if where else sdlc_config
    if where == ROUTES_PATH:
        config_text = roots.settings_text(config_text, None)
    layout_full = os.path.join(root, *LAYOUT_PATH.split('/'))
    if os.path.isfile(layout_full):
        layout_text = _read(layout_full)
    else:
        layout_text = _default_layout(root, impl, sdlc_config)
    if config_text is None or not roots.typed_declared_text(layout_text):
        return []
    scratch = tempfile.mkdtemp(prefix='onboard-sdlc-')
    try:
        try:
            ts = tickets.load(roots.resolve(pathlib.Path(root, '.sdlc'), config_text).tickets)
        except tickets.Fail as e:
            raise SetupError(str(e))
        subprocess.run(['git', 'init', '-q', scratch], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        _write(scratch, LAYOUT_PATH, layout_text)
        place = where or new_settings_file(root)
        _write(scratch, place, settings_block(config_text) if place == ROUTES_PATH else config_text)
        state = pathlib.Path(scratch, '.sdlc')
        tickets.write_router(state, ts)
        if not roots.local_state(state):  # T-1338: there the mailbox commands write them, with the mailbox
            messages.write_entries(str(state / 'messages'))
        out = []
        for folder, dirs, names in os.walk(scratch):
            dirs[:] = [d for d in dirs if d != '.git']
            for name in names:
                rel = os.path.relpath(os.path.join(folder, name), scratch).replace(os.sep, '/')
                if rel in (LAYOUT_PATH, place) or (
                        not existing and os.path.lexists(os.path.join(root, *rel.split('/')))):
                    continue
                with open(os.path.join(folder, name), 'rb') as f:
                    text = f.read().decode('utf-8', 'surrogateescape')
                out.append(Change(rel, None, 'create', 'missing', None, text, []))
        return sorted(out, key=lambda c: c.path)
    except (subprocess.CalledProcessError, tickets.Fail) as e:
        raise SetupError('could not render the .sdlc/ router files: %s' % e)
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


def run_setup(root, impl=None, dry_run=False, force=False, init=False, local=False, mode=None, out=None, err=None):
    """setup: print the diff (dry run) or write it. Returns the exit status.

    Without init only existing managed blocks are refreshed; every file init would create or
    append to is listed on stderr as `--init would <create|append a block to> <path>`, and a missing
    session-agent declaration with the command to choose one. With init a chosen agent is declared
    in .claude/settings.json (local: .claude/settings.local.json) unless a settings file names an agent.
    In a new repo with no project settings init adds the settings block with `work_root: docs/tickets` to the root AGENTS.md (T-0857,
    T-1337; settings_append) and the blocks name docs/tickets/; without init stderr lists it as `--init would set
    work_root: docs/tickets in AGENTS.md`. Existing settings are never changed. In a typed repo the routes block is a change of its own, chained on the
    root AGENTS.md text this run leaves: created or appended with init, refreshed without it when it exists (T-0996),
    reported and kept when edited by hand unless force (T-1192).
    A typed repo that has, or is getting, project settings also gets its missing .sdlc/ router files, work root entry and
    mailbox entry files (_sdlc_changes) as creates, and the docs set and routes block are planned with them.
    mode (a MODES key, otherwise keep the existing choice) picks the declared agent; an unknown mode is refused before any write. The
    typed root block renders for session_mode: the agent a settings file already names, else mode with init outside
    Codex, else the existing text or no choice.
    """
    impl, out, err = impl or REAL, out or sys.stdout, err or sys.stderr
    if mode is not None and mode not in MODES:
        err.write('onboard.py: unknown mode %s; choose one of %s\n' % (mode, ', '.join(sorted(MODES))))
        return 2
    rc, todo = _setup_todo(root, impl, err, force, init, local, mode)
    if rc:
        return rc
    if dry_run:
        for c in todo:
            out.write(_diff(c.path, c.old, c.new))
        return 0
    try:
        for c in todo:
            _write(root, c.path, c.new)
            out.write('%s %s\n' % ('created' if c.old is None else 'updated', c.path))
    except OSError as e:
        err.write('onboard.py: %s\n' % e)
        return 1
    return 0


def _setup_todo(root, impl, err, force=False, init=False, local=False, mode=None):
    """(exit status, the Changes run_setup writes, in order); the reports go to err. With init, an explicit mode that this run cannot apply,
    because of the session agent or because the root block cannot follow it, is exit status 1 and no Change (T-1400)."""
    try:
        config = impl.ticket_root(root)
    except (SetupError, OSError) as e:
        err.write('onboard.py: %s\n' % e)
        return 1, []
    if init and mode is not None:
        agent = impl.settings(root, local, mode)
        why = _mode_unapplied(root, agent, mode)
        if why:
            err.write(''.join('%s\n' % n for n in agent.notes) + 'onboard.py: nothing written: %s\n' % why)
            return 1, []
    sdlc_config = config.new if init and _changed(config) else None
    codex = _codex()
    rendered = session_mode(root, impl.settings, local, mode if init and not codex else None)
    try:
        sdlc = [] if _light(root, rendered, impl) else _sdlc_changes(root, impl, sdlc_config)
    except (SetupError, OSError) as e:
        err.write('onboard.py: %s\n' % e)
        return 1, []
    except LayoutError as e:
        err.write('%s:%d: %s\n' % (LAYOUT_PATH, e.line, e.reason))
        return 1, []
    changes = _plan_or_report(root, impl, force, err, sdlc_config, [c.path for c in sdlc] if init else (), rendered)
    if changes is None:
        return 1, []
    changes = changes + sdlc
    for c in changes:
        size = _size_note(c, c.new)
        for note in c.notes + ([size] if size else []):
            err.write(note + '\n')
    todo = [c for c in changes if _changed(c)]
    if not init:
        for c in todo:
            if not impl.refresh(c):
                err.write('--init would %s %s\n' % ('create' if c.old is None else 'append a block to', c.path))
        todo = [c for c in todo if impl.refresh(c)]
    if init and _changed(config):
        if any(c.path == ROUTES_PATH and c.label == 'malformed' for c in changes):
            err.write('not set: %s in %s: repair that file, then run setup --init again\n' % (config.new.strip(), ROUTES_PATH))
        else:
            todo.append(settings_append(root, todo, config))
    # after the filter: chained on what this run writes (T-0996); a config init creates plans the mailbox entry
    routes = _routes_for(root, todo + ([config] if init and _changed(config) else []), impl.routes,
                         force, impl.routes_edited)
    if routes is not None:
        for note in routes.notes:
            err.write(note + '\n')
        if _changed(routes):
            if init or impl.refresh(routes):
                todo.append(routes)
            else:
                err.write('--init would %s the routes block %s %s\n'
                          % (('create', 'in', ROUTES_PATH) if routes.old is None else ('add', 'to', ROUTES_PATH)))
    if _changed(config) and not init:
        err.write('--init would set %s in %s\n' % (config.new.strip(), new_settings_file(root)))
    if codex:
        err.write('%s\n%s\n' % (CODEX_AGENT_NOTE, _codex_instead()))
    else:
        agent = impl.settings(root, local, mode)
        if init:
            for note in agent.notes:
                err.write(note + '\n')
            if agent.label == 'missing' and not _changed(agent):
                err.write('agent: no mode chosen. To set one, run one of these commands:\n' + _mode_commands())
            if _changed(agent):
                todo.append(agent)
                if mode is None:
                    err.write('agent: no --mode given, so the mode is %s; %s\n' % (rendered, _switch_line(rendered)))
        elif agent.label == 'missing':
            err.write('--init --mode <mode> would set agent in %s\n' % agent.path)
    if init and mode is not None:
        try:
            _block_follows(root, impl, todo, changes, mode)
        except SetupError as e:
            err.write('onboard.py: nothing written: %s\n' % e)
            return 1, []
    return 0, todo


SKILL_NAME_RE = re.compile(r'\.agents/skills/[^/\s`)\]]+/SKILL\.md')


def route_warnings(root):
    """One advisory line when a folder contract under root (an AGENTS.md or CONTEXT.md, steps.agents_files) names a
    .agents/skills/<name>/SKILL.md path yet steps.repo_skill_routes(root) resolves no route (T-0677); else none.
    The line names the file, relative to root."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    try:
        import steps  # same scripts/ dir
    finally:
        sys.path.pop(0)
    named = None
    for f in steps.agents_files(root):
        try:
            m = SKILL_NAME_RE.search(f.read_text(encoding='utf-8'))
        except (OSError, UnicodeDecodeError):
            continue
        if m:
            named, where = m.group(0), os.path.relpath(str(f), root).replace(os.sep, '/')
            break
    if named is None or steps.repo_skill_routes(root):
        return []
    return ['warning: %s names %s but no skill route resolves; see steps.py routes' % (where, named)]


def _typed_layout(root, impl):
    """Whether plan renders the typed set: docs/layout.md, or the layout plan creates when it is missing, declares
    typed folder files. Call after plan succeeded, which parsed the same file."""
    full = os.path.join(root, *LAYOUT_PATH.split('/'))
    if os.path.isfile(full):
        return parse_layout(full).typed
    return _parse_layout_text(_default_layout(root, impl), LAYOUT_PATH).typed


def run_check(root, impl=None, out=None, err=None, resolver=None, warner=None):
    """check: one `<label> <path>` line per file; 1 unless all are current or present. The session-agent
    line is required in hybrid outside Codex. Route warnings (route_warnings, on stderr) and the legacy layout
    hint (impl.hint, one stderr line in an undeclared repo) never change the exit status. A typed repo adds
    `<label> AGENTS.md routes block` (current, stale, edited, missing or malformed), which counts like a managed block.
    T-1183: in a typed repo stderr names the root block's mode (`block: mode <mode> in AGENTS.md`) and, when it differs
    from session_mode, adds a mismatch line; neither changes the exit status. The v1 and v2 blocks have no mode."""
    impl, out, err = impl or REAL, out or sys.stdout, err or sys.stderr
    for w in (warner or route_warnings)(root):
        err.write(w + '\n')
    changes = _plan_or_report(root, impl, False, err)
    if changes is None:
        return 1
    for line in impl.hint(root) + settings_size(root):
        err.write(line + '\n')
    for c in changes:
        size = _size_note(c, c.old)
        for note in c.notes + ([size] if size else []):
            err.write(note + '\n')
        out.write('%s %s\n' % (c.label, c.path))
    routes = _routes_for(root, [], impl.routes, edited=impl.routes_edited)
    if routes is not None:
        for note in routes.notes:
            err.write(note + '\n')
        out.write('%s %s routes block\n' % (routes.label, routes.path))
        changes = changes + [routes]
    agent = impl.settings(root)
    if agent.label == 'missing' and (agent.old is not None or os.path.isfile(os.path.join(root, LOCAL_SETTINGS_PATH))):
        out.write('missing "agent" in %s\n' % (agent.path if agent.old is not None else LOCAL_SETTINGS_PATH))
    else:
        out.write('%s %s\n' % (agent.label, agent.path))
    if agent.label == 'current':
        named = json.loads(agent.old)['agent']
        for mode in (m for m, a in MODES.items() if a == named):
            err.write('agent: mode %s in %s\n' % (mode, agent.path))
    root_full = os.path.join(root, 'AGENTS.md')
    got = block_mode(_read(root_full) if os.path.isfile(root_full) else None, impl.find_block)
    missing_agent = False
    if got is not None and _typed_layout(root, impl):
        if got in ('hybrid', 'factory') and agent.label in ('missing', 'malformed') and not _codex():
            err.write('missing "agent" for %s mode. Run %s\n' % (got, _command('mode', got)))
            missing_agent = got == 'hybrid'
        want = session_mode(root, impl.settings)
        err.write('block: mode %s in AGENTS.md\n' % got)
        if got != want:
            err.write('block: mode %s in AGENTS.md differs from the declared agent\'s mode %s\n' % (got, want))
    problems = (resolver or resolve_entries)(root)
    for p in problems:
        out.write(p + '\n')
    return 0 if all(c.label in ('current', 'present') for c in changes) and not problems and not missing_agent else 1


# ---------------------------------------------------------------- the mode: ask, start and mode (T-1400)

def _codex():
    """True when the host is Codex: SDLC_BACKEND decides when it is set, else the variables of a Codex session."""
    backend = os.environ.get('SDLC_BACKEND')
    return backend == 'codex' if backend else bool(os.environ.get('CODEX_THREAD_ID') or os.environ.get('CODEX_SANDBOX'))


def _codex_instead():
    agents = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'agents')
    return ('Instead, begin each new Codex session with: "Read %s and work as it says." hybrid.md and factory.md beside it are the other '
            'two modes.' % os.path.join(agents, 'live.md'))


def _command(*args):
    """The command line of this script with args, which a person can paste."""
    return ' '.join(['python3', shlex.quote(os.path.abspath(__file__))] + [shlex.quote(a) for a in args])


def _mode_commands():
    return ''.join(_command('start', '--mode', name) + '\n' for name, _ in MODE_TEXT)


def _switch_line(mode):
    """How to switch away from mode, or to any mode when mode is None."""
    names = [name for name, _ in MODE_TEXT if name != mode]
    return 'to switch: /sdlc:onboard mode %s (or %s); in a terminal: %s' % (names[0], ' or '.join(names[1:]), _command('mode', names[0]))


def _mode_unapplied(root, agent, mode):
    """Why the session-agent declaration agent (a Change) leaves the repository without mode, and the command that helps; '' when it names
    mode or is about to."""
    if _codex():
        return 'Codex has no setting for a session agent. Set up the files without a mode: %s\n%s' % (_command('start'), _codex_instead())
    if agent.label == 'missing' or agent.label == 'current' and json.loads(agent.old)['agent'] == MODES[mode]:
        return ''
    if agent.label == 'malformed':
        return 'repair %s, then run this again' % agent.path
    full = os.path.join(root, ROUTES_PATH)
    command = 'mode' if os.path.isfile(full) and block_mode(_read(full)) else 'start'
    args = [command, mode] if command == 'mode' else [command, '--mode', mode]
    return 'to use mode %s: %s' % (mode, _command(*args + (['--replace-agent'] if agent.label == 'other' else [])))


def _agent_span(text):
    """(start, end) of the value of the last top-level "agent" key in text, a JSON object, or None. The last one counts for a reader."""
    decode, i, span = json.JSONDecoder().raw_decode, text.index('{') + 1, None
    skip = re.compile(r'[\s,:]*')
    while True:
        i = skip.match(text, i).end()
        if text[i] == '}':
            return span
        key, i = decode(text, i)
        start = skip.match(text, i).end()
        _, i = decode(text, start)
        if key == 'agent':
            span = start, i


def agent_switch(root, mode, replace=False):
    """The declaration of mode's session agent as a Change: the present one when it names that agent, else one that writes it in the file that
    wins, label missing, every other byte kept. A SetupError when a settings file is no JSON object, or when the agent there is not one of
    sdlc and replace is not given."""
    for path, _, data in _settings_files(root):
        if isinstance(data, ValueError):
            raise SetupError('%s is no valid JSON object (%s); repair it, then run this again' % (path, data))
    agent = settings_change(root, mode=mode)
    if agent.label == 'missing' or not _mode_unapplied(root, agent, mode):
        return agent
    if agent.label == 'other' and not replace:
        raise SetupError('%s names the session agent %s, which is not from sdlc, and it stays; %s'
                         % (agent.path, json.loads(agent.old)['agent'], _mode_unapplied(root, agent, mode)))
    start, end = _agent_span(agent.old)
    return agent._replace(action='replace', label='missing', notes=[], new=agent.old[:start] + json.dumps(MODES[mode]) + agent.old[end:])


BLOCK_HELP = {
    'edited': 'its sdlc part was edited by hand. This puts the standard text back and drops those edits: %s',
    'malformed': 'repair the marker lines of its sdlc part, then run this again',
    'newer': 'a newer sdlc wrote its sdlc part; update the plugin, then run this again',
    'unmanaged': 'it is a symbolic link, which sdlc never writes through; put a file there, then run this again',
}


def _block_follows(root, impl, todo, changes, mode):
    """A SetupError unless the root AGENTS.md, as todo leaves it, has the text of mode. Only the typed block has a text per mode."""
    if not _typed_layout(root, impl):
        return
    full = os.path.join(root, ROUTES_PATH)
    text = next((c.new for c in reversed(todo) if c.path == ROUTES_PATH), None) or (_read(full) if os.path.isfile(full) else None)
    if block_mode(text, impl.find_block) == mode:
        return
    entry = next((c for c in changes if c.path == ROUTES_PATH), None)
    why = 'docs/layout.md freezes it' if entry is None else BLOCK_HELP.get(entry.label, '')
    if entry is not None and any(HOLDS_NOTE in n for n in entry.notes) or not why:
        why = HOLDS_NOTE
    raise SetupError('%s cannot get the text of mode %s: %s' % (ROUTES_PATH, mode, why % _command('setup', '--force') if '%s' in why else why))


STOPS = (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)


@contextlib.contextmanager
def _stops_raise():
    """Ctrl-C, a kill and a closed terminal raise a SetupError in here, so that a write that has begun is undone."""
    def stop(number, frame):
        raise SetupError('stopped by signal %d' % number)
    before = [(s, signal.signal(s, stop)) for s in STOPS]
    try:
        yield
    finally:
        for s, handler in before:
            signal.signal(s, handler)


def _ignore_stops():
    for s in STOPS:
        signal.signal(s, signal.SIG_IGN)


def _merged(todo):
    """[(path, old, new)]: one row per file of todo, whose later Changes of a file go on from the earlier ones."""
    files = collections.OrderedDict()
    for c in todo:
        files[c.path] = (files[c.path][0] if c.path in files else c.old, c.new)
    return [(path, old, new) for path, (old, new) in files.items()]


def _write_together(root, files, hook=None):
    """Write files, rows of _merged, all of them or none. Every new text and a copy of every old one lies ready beside its file before the
    first file is replaced, and an error or a stop puts the old state back. hook(step) runs after each step, for the selftest."""
    hook = hook or (lambda step: None)
    ready, folders, moved = [], [], []

    def clean():
        for path in ready:
            with contextlib.suppress(FileNotFoundError):
                os.remove(path)
    with _stops_raise():
        try:
            rows = []
            for path, old, new in files:
                full = os.path.realpath(os.path.join(root, *path.split('/')))
                if os.path.lexists(full) and not os.path.isfile(full):
                    raise SetupError('%s is not a file' % path)
                if (_read(full) if os.path.isfile(full) else None) != old:
                    raise SetupError('%s changed in the meantime; run this again' % path)
                missing, folder = [], os.path.dirname(full)
                while not os.path.isdir(folder):
                    missing.insert(0, folder)
                    folder = os.path.dirname(folder)
                for folder in missing:
                    folders.append(folder)
                    os.mkdir(folder)
                names = ['%s.sdlc-%d-%s' % (full, os.getpid(), n) for n in ('new', 'old')]
                for name, text in zip(names, (new, old)):
                    if text is not None:
                        ready.append(name)
                        with open(name, 'xb') as f:
                            f.write(text.encode('utf-8', 'surrogateescape'))
                        if old is not None:
                            shutil.copymode(full, name)
                if old is not None:
                    open(full, 'r+b').close()  # a file its owner made read-only is an error, as it is for a plain write
                rows.append((path, full, names, old))
                hook('ready ' + path)
            for path, full, names, old in rows:
                moved.append((full, names[1], old))
                os.replace(names[0], full)
                hook('wrote ' + path)
            _ignore_stops()  # from here on the new state stands
        except Exception as e:
            _ignore_stops()
            for full, kept, old in reversed(moved):
                try:
                    if old is not None:
                        os.replace(kept, full)
                    elif os.path.lexists(full):
                        os.remove(full)
                except OSError as again:
                    raise SetupError('%s; then %s could not be put back: %s' % (e, full, again))
            clean()
            for folder in reversed(folders):
                with contextlib.suppress(OSError):
                    os.rmdir(folder)
            raise SetupError('%s; nothing was changed' % e)
        clean()


OPEN_SHOWN = 5  # tickets, and lanes, that a switch names
STAYS = {
    'live': 'They stay as they are. A live session goes on with one only when you ask for it by name.',
    'hybrid': 'They stay as they are. A hybrid session finishes the open lanes, and takes up a ticket when you ask for it.',
    'factory': 'They stay as they are. The factory finishes the open lanes and works on the tickets.',
}


def _open_work(root, mode):
    """The lines that name the open tickets and lanes, and say what mode does with them; [] when there are none."""
    import pathlib
    import lane_shared
    import tickets  # function-local: tickets.py imports this module at its top level
    try:
        rows = [('tickets', ['%s %s' % (m.get('id', slug), m.get('title', '')) for slug, m in
                             tickets.load(roots.resolve(pathlib.Path(root, '.sdlc')).tickets)
                             if not slug.startswith('.') and m.get('status') not in ('done', 'dropped')]),
                ('lanes', [d['lane'] for d in lane_shared.discover(lane_shared.Ctx(root)) if d['owner']])]
    except Exception as e:  # advice only: whatever is wrong there must not stop the switch
        return ['Open tickets and lanes could not be listed: %s' % e]
    lines = []
    for what, names in rows:
        if names:
            lines.append('Open %s: %d' % (what, len(names)))
            lines += ['  %s' % textwrap.shorten(n, 76, placeholder=' ...') for n in names[:OPEN_SHOWN]]
            lines += ['  and %d more' % (len(names) - OPEN_SHOWN)] if len(names) > OPEN_SHOWN else []
    return lines + [STAYS[mode]] if lines else []


def _made(todo):
    """The line that counts the files a run has written; '' for none."""
    files = _merged(todo)
    return 'Written: %d new files, %d changed. They are not committed yet.\n' % (
        sum(old is None for _, old, _ in files), sum(old is not None for _, old, _ in files)) if files else ''


def _ending(root, agent, wrote):
    """The last lines of start and mode: what is set and where, what comes next, and how to switch. agent: the declaration as a Change;
    wrote: whether this run changed the session agent or its text."""
    if _codex():
        return ['Codex has no setting for a session agent, so no mode is set.', _codex_instead()]
    named = json.loads(agent.new or agent.old)['agent']
    mode = next((m for m, a in MODES.items() if a == named), None)
    lines = ['Mode: %s' % mode if mode else 'Session agent: %s, which is not from sdlc. No mode is set.' % named,
             '  set in %s%s' % (os.path.join(root, *agent.path.split('/')),
                                ' (only for you: this file is not shared)' if agent.path == LOCAL_SETTINGS_PATH else '')]
    entry = os.path.join(root, ROUTES_PATH)
    if mode and os.path.isfile(entry) and block_mode(_read(entry)) == mode:
        lines.append('  with its text in %s' % entry)
    if roots.light(root):
        lines.append('There is no ticket folder yet. The first ticket makes it, with the files in docs/ that it needs.')
    if wrote:
        lines.append('Start a new session now. A session that is already open keeps working the old way.')
    line = _switch_line(mode)
    return lines + [line[0].upper() + line[1:] + ('' if mode else ' --replace-agent')]


def _recent_authors(root):
    """How many people wrote the commits of the last RECENT_DAYS days that lead to HEAD. One person with two names or two addresses is one,
    and a bot is none."""
    try:
        text = _git_text(root, 'log', '--since=%d.days' % RECENT_DAYS, '--format=%aN%x00%aE')
    except SetupError:  # no commit yet
        return 0
    people = [line.lower().split('\0') for line in text.splitlines() if '\0' in line and '[bot]' not in line]  # git can print a signature too
    return min(len({name for name, _ in people}), len({mail for _, mail in people}))


def suggest(root):
    """(mode, the sentence that suggests it and says why), by the first row of SUGGESTIONS that holds. Reads only."""
    entry = os.path.join(root, ROUTES_PATH)
    facts = Facts(block_mode(_read(entry)) if os.path.isfile(entry) else None, _has_tickets(root), _recent_authors(root),
                  any(TEST_FILE.search(p) for p in _visible(root)), bool(_git_text(root, 'remote').strip()))
    mode, why = next((mode or facts.mode, why) for mode, holds, why in SUGGESTIONS if holds(facts))
    return mode, 'Suggested: %s, because %s.' % (mode, why.format(authors=facts.authors))


def run_ask(root, out=None, err=None):
    """ask: print the question, one line per mode, the suggested one first, and the suggestion with its reason, exit 0. Exit 3 when there is nothing to ask, because a session agent is set or the host
    is Codex; the lines say so, and `start` without a mode goes on."""
    out, err = out or sys.stdout, err or sys.stderr
    if _codex():
        out.write('Codex has no setting for a session agent, so there is no mode to choose.\n%s\n' % _codex_instead())
        return 3
    agent = settings_change(root)
    if agent.label == 'malformed':
        err.write('onboard.py: %s; %s\n' % (agent.notes[0], _mode_unapplied(root, agent, None)))
        return 1
    if agent.label != 'missing':
        out.write('There is nothing to ask: %s already names the session agent %s.\n' % (agent.path, json.loads(agent.old)['agent']))
        return 3
    try:
        mode, why = suggest(root)
    except SetupError as e:
        err.write('onboard.py: %s\n' % e)
        return 1
    out.write('%s\n%s%s\n' % (QUESTION, ''.join('  %-8s %s\n' % row for row in sorted(MODE_TEXT, key=lambda row: row[0] != mode)), why))
    return 0


PREVIEW_FILES, PREVIEW_NOTES = 6, 2  # rows of a preview, which fits on a screen of 24 lines


def _preview(files, notes, agent, command):
    """The short preview: the counts, what happens to each existing file, and what is left alone."""
    new = [path for path, old, _ in files if old is None]
    changed = [(path, old, text) for path, old, text in files if old is not None]
    folders = collections.Counter(path.rpartition('/')[0] or 'the top folder' for path in new)
    lines = ['New files: %d%s' % (len(new), ' (%s)' % ', '.join('%d in %s' % (n, folder) for folder, n in folders.most_common(3))
                                  if new else ''), 'Changed files: %d' % len(changed)]
    for path, old, text in changed[:PREVIEW_FILES]:
        what = 'gets an added part' if text.startswith(old) else 'its sdlc part is renewed'
        if path == agent.path:
            before = json.loads(old).get('agent')
            what = 'session agent %s%s' % ('%s becomes ' % before if before else '', json.loads(text)['agent'])
        lines.append('  %s: %s' % (path, what))
    if len(changed) > PREVIEW_FILES:
        lines.append('  and %d more' % (len(changed) - PREVIEW_FILES))
    lines.append('Everything you wrote yourself stays as it is.')
    lines += ['Left alone: %s' % textwrap.shorten(n, 140, placeholder=' ...') for n in notes[:PREVIEW_NOTES]]
    if len(notes) > PREVIEW_NOTES:
        lines.append('and %d more: %s' % (len(notes) - PREVIEW_NOTES, _command('check')))
    return lines + ['The full text: %s' % command]


def _bare_checkout(root):
    """Use probe's default branch, including its rejection of branches owned by lanes."""
    from lane_shared import Ctx, LaneError
    try:
        ctx = Ctx(root)
    except LaneError as e:
        raise SetupError(str(e)) from e
    if not ctx.wts[0]['bare'] or not ctx.main:
        raise SetupError('no main checkout: the bare HEAD must name an existing local branch outside the lanes')
    paths = [w['path'] for w in ctx.wts if not w['bare'] and w['branch'] == ctx.main]
    if len(paths) != 1 or repo_root(paths[0]) != paths[0]:
        raise SetupError('no main checkout: check out %s in exactly one worktree' % ctx.main)
    # Git can still list a moved worktree after another clone takes its place.
    path = paths[0]
    common = _git_text(path, 'rev-parse', '--git-common-dir').rstrip('\n')
    if (os.path.realpath(os.path.join(path, common)) != os.path.realpath(ctx.common)
            or _git_text(path, 'rev-parse', '--symbolic-full-name', 'HEAD').rstrip('\n') != 'refs/heads/' + ctx.main):
        raise SetupError('no main checkout: the registered worktree no longer holds this repository’s default branch')
    return path


def _require_main(root, *args):
    """A linked tree has its own Git directory and its own copies of both mode files."""
    dirs = _git_text(root, 'rev-parse', '--git-dir', '--git-common-dir').splitlines()
    if len(dirs) != 2:
        raise SetupError('cannot identify the main checkout')
    if (os.path.realpath(os.path.join(root, dirs[0])) == os.path.realpath(os.path.join(root, dirs[1]))
            and repo_root(root)):
        return
    command = _command(*args)
    from lane_shared import common_is_bare, LaneError
    try:
        bare = common_is_bare(os.path.realpath(os.path.join(root, dirs[1])))
    except LaneError as e:
        raise SetupError(str(e)) from e
    if bare:
        try:
            main = _bare_checkout(root)
        except SetupError as e:
            raise SetupError('%s. Then run:\n%s' % (e, command)) from e
        if os.path.realpath(root) == os.path.realpath(main):
            return
    else:
        # For a submodule, Git lists its metadata directory. Resolve core.worktree as for the lane root.
        import wtroot
        main = wtroot.main_top(root)
        main = main and os.path.realpath(main)  # core.worktree may name it through a link, Git answers without one
        if not main or main == os.path.realpath(root) or repo_root(main) != main:
            raise SetupError('cannot locate the main checkout. Run there:\n%s' % command)
    raise SetupError('a switch here would affect only this worktree. Run in the main checkout:\ncd %s && %s'
                     % (shlex.quote(main), command))


def run_start(root, mode=None, replace=False, preview=False, dry_run=False, yes=False, out=None, err=None, read=input, hook=None):
    """start: set the repository up as mode in one run: the files, the settings block, the session agent, its text in AGENTS.md, and the check.
    Everything is written, or nothing. Without a mode the session agent that is there stays; when there is none, the run takes the suggestion and says so (T-1401).
    An unknown mode is exit status 2. preview prints the short preview, dry_run the full text; without yes the run asks once, and no answer is a no."""
    out, err = out or sys.stdout, err or sys.stderr
    say = lambda lines: out.write(''.join('%s\n' % line for line in lines))  # noqa: E731
    impl, notes = REAL, io.StringIO()
    if mode is not None and mode not in MODES:  # not argparse: onboard.sh shows this line and asks again
        err.write('onboard.py: "%s" is no mode; the modes are %s\n' % (mode, ', '.join(name for name, _ in MODE_TEXT)))
        return 2
    try:
        options = (['--mode', mode] if mode else []) + (['--replace-agent'] if replace else [])
        action = ['--preview'] if preview else ['--dry-run'] if dry_run else ['--yes'] if yes else []
        _require_main(root, 'start', *options, *action)
        agent = settings_change(root)
        if mode is None and agent.label == 'missing' and not _codex():
            mode, why = suggest(root)
            say([why, 'No mode was given, so %s.' % ('this run takes it' if yes else 'the preview is for that mode; nothing is written without a yes')])
        if mode is not None:
            agent = agent_switch(root, mode, replace)
            impl = REAL._replace(settings=lambda root, local=False, mode=None: agent)
        elif agent.label == 'malformed':
            raise SetupError('%s; %s' % (agent.notes[0], _mode_unapplied(root, agent, mode)))
        rc, todo = _setup_todo(root, impl, notes, init=True, mode=mode)
        if rc:
            err.write(notes.getvalue())
            return rc
        files = _merged(todo)
        left = [n for n in notes.getvalue().splitlines() if not n.startswith(('size ', 'agent: Codex', 'Instead, '))]
        same = (['--mode', mode] if mode else []) + (['--replace-agent'] if replace else [])
        full = _command('start', *same + ['--dry-run'])
        if dry_run:
            out.write(''.join(_diff(*row) for row in files))
            return 0
        if not files:
            say(['Nothing to change.'])
        elif not yes:
            say(['Preview%s. Nothing is written yet.' % (' of mode ' + mode if mode else '')] + _preview(files, left, agent, full))
        if preview:
            return 0
        if files and not yes:
            try:
                answer = read('Write this? [y/N] ')
            except (EOFError, KeyboardInterrupt):
                err.write(_mode_commands())
                raise SetupError('no answer, so nothing was written. To write it without the question: %s' % _command('start', *same + ['--yes']))
            if answer.strip().lower() not in ('y', 'yes'):
                err.write(_mode_commands())
                say(['Nothing was written.'])
                return 0
        switched = mode is not None and _changed(agent)
        work = _open_work(root, mode) if switched else []
        _write_together(root, files, hook)
    except (SetupError, OSError, roots.Fail) as e:
        err.write('onboard.py: %s\n' % e)
        return 1
    out.write(_made(todo))
    found = io.StringIO()
    run_check(root, out=found, err=io.StringIO())
    fine = ['unmanaged CLAUDE.md'] if os.path.realpath(os.path.join(root, 'CLAUDE.md')) == os.path.realpath(os.path.join(root, ROUTES_PATH)) else []
    wrong = [ln for ln in found.getvalue().splitlines()  # the declaration is in the ending; a CLAUDE.md that is a link to AGENTS.md reads the same
             if not ln.startswith(('current ', 'present ')) and not ln.endswith((agent.path, LOCAL_SETTINGS_PATH)) and ln not in fine]
    say(['Check: these need your attention:'] + ['  ' + ln for ln in wrong] if wrong else ['Check: every file is in order.'])
    say(work + _ending(root, agent, switched))
    return 1 if wrong else 0


def run_mode(root, mode, replace=False, out=None, err=None, hook=None):
    """mode: switch a repository that is set up to another mode: the session agent and the matching text of the root AGENTS.md, both or none."""
    out, err = out or sys.stdout, err or sys.stderr
    try:
        _require_main(root, 'mode', mode, *(['--replace-agent'] if replace else []))
        if _codex():
            raise SetupError(_mode_unapplied(root, settings_change(root), mode))
        agent = agent_switch(root, mode, replace)
        impl = REAL._replace(settings=lambda root, local=False, mode=None: agent)
        if roots.light(root):  # T-1401: the other modes need the files that the light setup left out
            notes = io.StringIO()
            rc, todo = _setup_todo(root, impl, notes, init=True, mode=mode)
            if rc:
                err.write(notes.getvalue())
                return rc
        else:
            changes = [c for c in plan(root, impl, mode=mode) if c.path == ROUTES_PATH]
            if any(c.action in ('create', 'append') for c in changes):
                raise SetupError('this repository is not set up yet; run %s'
                                 % _command('start', '--mode', mode, *(['--replace-agent'] if replace else [])))
            todo = [c for c in changes + [agent] if _changed(c)]
            _block_follows(root, impl, todo, changes, mode)
        work = _open_work(root, mode) if todo else []
        _write_together(root, _merged(todo), hook)
    except LayoutError as e:
        err.write('%s:%d: %s\n' % (LAYOUT_PATH, e.line, e.reason))
        return 1
    except (SetupError, OSError) as e:
        err.write('onboard.py: %s\n' % e)
        return 1
    lines = work + _ending(root, agent, bool(todo))
    out.write(_made(todo) if any(c.old is None for c in todo) else '')
    out.write(''.join('%s\n' % line for line in ([] if todo else ['Nothing to change.']) + lines))
    return 0


def no_ticket_yet(root):
    """True in a light setup without a ticket (T-1401): it has no ticket folder, so there is no roadmap or guidance to write or to miss."""
    return roots.light(root) and not _has_tickets(root)


def grow(root):
    """Give a light setup that has its first ticket the files that tickets need (T-1401). tickets.write_roadmap, the one caller, runs it
    before it writes. The session agent stays as it is. What goes wrong is said on stderr and does not stop the ticket."""
    if not roots.light(root):
        return
    err, notes = sys.stderr, io.StringIO()
    try:
        rc, todo = _setup_todo(root, REAL, notes, init=True)
        todo = [c for c in todo if c.path != SETTINGS_PATH]
        if not rc:
            _write_together(root, _merged(todo))
            err.write('The first ticket needs more files than the light setup has. ' + _made(todo))
    except SetupError as e:
        rc = 1
        notes.write('onboard.py: %s\n' % e)
    err.write(''.join(line + '\n' for line in notes.getvalue().splitlines() if not line.startswith(('size ', 'agent: ', 'Instead, '))))
    if rc:
        err.write('The files that tickets need are not made. To make them: %s\n' % _command('start'))


# ---------------------------------------------------------------- migrate-context

# T-0921, docs/specs/repo-onboarding/icm-layout.md, Upgrade path steps 3 to 6: per docs/ folder, copy the AGENTS.md text
# outside its block into a CONTEXT.md with a fresh v2 block, verify the copy on disk, remove the old pair; then declare
# `## Folder contracts` / `- CONTEXT.md` in docs/layout.md and refresh the managed blocks. Folders run deepest first,
# so a hub's fresh block links child contracts that exist. Every step is safe to rerun: a CONTEXT.md left beside its
# AGENTS.md is verified, not rewritten, and the declaration and the refresh run on every --apply.
# The last sdlc plugin version (plugin.json) that cannot read what the writer half leaves. 1.3.0 (release 1.0.23)
# reads CONTEXT.md folders but not a declared `.sdlc` router or mailbox (its messages.py list rejects a declared
# mailbox), so the minimum names 1.3.0, not 1.2.0 (T-0933).
DUAL_READ_AFTER = '1.3.0'  # the readers that accept CONTEXT.md (T-0921)
TYPED_AFTER = '1.6.3'  # T-0996: the first release after this one reads and writes the typed folder files
MIN_VERSION_LINE = ('minimum: every host working this repository runs an sdlc plugin newer than %s (plugin.json '
                    'version), whose readers and writers know the typed folder files; an older host fails '
                    'docs_check.py after the move and its tickets.py roadmap writes the .sdlc/ forwarders back'
                    % TYPED_AFTER)
MANAGED_LINE = re.compile(r'^<!-- [A-Za-z0-9-]+:managed:(start|end)\b.*-->$')  # any writer's marker, sdlc-lite too
RECORD_NAME = re.compile(r'^(?:\.|\d)|^archive$')  # a ticket or task folder, a closed one, or the archive
MIGRATE_TMP = '.CONTEXT.md.migrate-tmp'
KEPT_TEXT = 'kept %s: it holds other text; removed only its @AGENTS.md import\n'

Scope = collections.namedtuple('Scope', 'frozen reports works named')
Scope.__doc__ = ('frozen: the layout\'s frozen patterns. reports: docs/<home> of each reports-kind home. works: the '
                 'work roots under docs/ (the layout\'s work home and the ticket root). named: folders --path names.')
Move = collections.namedtuple('Move', 'folder old region source exists claude stub')
Move.__doc__ = ('One folder to migrate. old: its AGENTS.md text. region: the managed region the CONTEXT.md gets (None: '
                'no block). source: where region comes from. exists: a CONTEXT.md is already there (verify only). '
                'claude: CLAUDE.md text (\'\' for a link) or None. stub: removal plan for it (stub, text, none, link: a '
                'symbolic link to the folder\'s AGENTS.md, removed with it).')
REMOVED_STUBS = ('stub', 'link')


class MigrateStop(Exception):
    """Raised only by a selftest hook, to stop a run between two steps as a kill would."""


def _below(path, folder):
    return path.startswith(folder + '/')


def _home_kind(layout, home):
    key = home.rstrip('/')
    return layout.kinds[home]['kind'] if home in layout.kinds else (key if key in DOC_KINDS else None)


def _scope(root, layout, named):
    works = {'docs/' + h.rstrip('/') for h in layout.homes if _home_kind(layout, h) == 'work'}
    tickets = (_sdlc_paths(root)[3] or '').rstrip('/')
    if _below(tickets, 'docs'):
        works.add(tickets)
    reports = tuple('docs/' + h.rstrip('/') for h in layout.homes if _home_kind(layout, h) == 'reports')
    return Scope(tuple(layout.frozen), reports, tuple(sorted(works)), frozenset(named))


def _record_folder(root, folder, scope):
    """True when folder sits below a work root inside a ticket or task folder (a numbered, dotted or archive segment,
    or an ancestor holding a handoff.md): a run record, never rewritten."""
    for work in scope.works:
        if not _below(folder, work):
            continue
        rel = folder[len(work) + 1:].split('/')
        if any(RECORD_NAME.match(s) for s in rel):
            return True
        if any(os.path.isfile(os.path.join(root, *work.split('/'), *rel[:i], 'handoff.md')) for i in range(1, len(rel) + 1)):
            return True
    return False


EVIDENCE_SKIP = 'report evidence folder'


def _skip_folder(root, folder, scope, write_once=True, named_evidence=True):
    """Why folder (docs or below) is not migrated (design Upgrade path step 5), or None. A report evidence folder
    moves only when --path names it (T-0996); named_evidence=False is the selftest's defect that skips it anyway."""
    if write_once:
        if any(s.startswith('.') for s in folder.split('/')):
            return 'closed or hidden folder'
        if (folder not in scope.named or not named_evidence) and any(_below(folder, h) for h in scope.reports):
            return EVIDENCE_SKIP  # T-0996: --path names one evidence folder to move
        if _record_folder(root, folder, scope):
            return 'work record folder'
    if folder not in scope.named and _frozen(scope.frozen, folder + '/AGENTS.md'):
        return 'frozen path; name it with --path'
    return None


def _skip_file(root, path, scope):
    """True when --rewrite-refs leaves path alone: the write-once set (a dotted folder such as .sdlc/ or a closed
    ticket, a reports home and its evidence, a work record) and frozen paths, except a folder contract --path names."""
    folder, _, name = path.rpartition('/')
    named = folder in scope.named and name == CONTRACT
    if any(s.startswith('.') for s in path.split('/')[:-1]):
        return True
    if not named and any(folder == h or _below(folder, h) for h in scope.reports):
        return True
    if _record_folder(root, folder, scope):
        return True
    return _frozen(scope.frozen, path) and not named


def _contract_names(root, folder):
    """Names in folder that case-fold to context.md, from the listing (a case-insensitive disk answers isfile for
    any case)."""
    try:
        names = os.listdir(os.path.join(root, *folder.split('/')))
    except OSError:
        return []
    return sorted(n for n in names if n.casefold() == CONTRACT.casefold())


def _outside(text, foreign=True):
    """The text outside the sdlc managed block, before and after joined. A block another writer marks (sdlc-lite)
    is hand-written text here. foreign=False is the selftest's defect that drops such blocks too."""
    if not foreign:
        text = re.sub(r'(?ms)^<!-- [A-Za-z0-9-]+:managed:start\b.*?^<!-- [A-Za-z0-9-]+:managed:end -->\n?', '', text)
    found = find_block(text)
    if found.status != 'block':
        return text
    lines = _split_keep(text)
    return ''.join(lines[:found.block.start]) + ''.join(lines[found.block.end + 1:])


def _carry_key(text):
    """The carried bytes as verify hashes them: line endings as digest() reads them, one final newline."""
    return text if not text or text.endswith('\n') else text + '\n'


def _old_region(text):
    found = find_block(text)
    if found.status != 'block':
        return None
    return ''.join(_split_keep(text)[found.block.start:found.block.end + 1]).replace('\r\n', '\n')


def _stub_kind(text):
    """stub: the file is only an @AGENTS.md import, bare or inside one writer's managed markers. text: it imports
    AGENTS.md and holds other text. none: no import."""
    imports = other = 0
    for line, fenced in scan_lines(text):
        if not line.strip():
            continue
        if not fenced and line.rstrip() in IMPORTS:
            imports += 1
        elif not (not fenced and MANAGED_LINE.match(line.strip())):
            other += 1
    return 'none' if not imports else ('stub' if not other else 'text')


def _strip_import(text):
    """text without its @AGENTS.md import lines; markers that wrapped only the import go with it."""
    lines = _split_keep(text)
    drop = set()
    for i, (line, fenced) in enumerate(scan_lines(text)):
        if fenced or line.rstrip() not in IMPORTS:
            continue
        drop.add(i)
        if 0 < i < len(lines) - 1:
            m1, m2 = MANAGED_LINE.match(lines[i - 1].strip()), MANAGED_LINE.match(lines[i + 1].strip())
            if m1 and m2 and m1.group(1) == 'start' and m2.group(1) == 'end':
                drop.update((i - 1, i + 1))
    return ''.join(ln for i, ln in enumerate(lines) if i not in drop)


def _link_set(text, folder):
    out = set()
    for target in _targets(text):
        if re.match(r'^([a-zA-Z][a-zA-Z0-9+.-]*:|#|/|~)', target):
            continue
        rel = target.split('#', 1)[0].split('?', 1)[0]
        if rel:
            out.add(posixpath.normpath(posixpath.join(folder, rel)))
    return out


def _verify(old, new, folder, foreign=True, check_hash=True, check_links=True):
    """Problems with a copy (design Upgrade path step 4, Verify): the carried bytes hash unequal to the source's text
    outside its block, or a link target of the old file the new one does not link. A target counts as linked through
    the CONTEXT.md of another folder that holds it (a child entry, a home README), since that contract lists it."""
    problems = []
    found = find_block(new)
    if found.status == 'malformed':
        problems.append('the copy has a malformed block: %s' % found.reason)
    if check_hash and digest(_carry_key(_outside(old, foreign))) != digest(_carry_key(_outside(new, foreign))):
        problems.append('the carried text does not hash equal to the text outside the old block')
    if check_links:
        have = _link_set(new, folder)
        for p in sorted(_link_set(old, folder)):
            holder = posixpath.dirname(p)
            if p not in have and not (holder != folder and posixpath.join(holder, CONTRACT) in have):
                problems.append('the copy does not link %s' % p)
    return problems


def _write_atomic(root, path, text):
    full = os.path.join(root, *path.split('/'))
    os.makedirs(os.path.dirname(full), exist_ok=True)
    tmp = os.path.join(os.path.dirname(full), MIGRATE_TMP)
    with open(tmp, 'wb') as f:
        f.write(text.encode('utf-8', 'surrogateescape'))
    os.replace(tmp, full)


def _contract_folders(root):
    """Every folder under docs/ (dotted folders pruned) whose listing holds CONTEXT.md, tracked or not."""
    found = []
    for folder, dirs, names in os.walk(os.path.join(root, 'docs')):
        dirs[:] = sorted(d for d in dirs if not d.startswith('.'))
        if CONTRACT in names:
            found.append(os.path.relpath(folder, root).replace(os.sep, '/'))
    return found


def _ref_maps(root, scope, moves=(), write_once=True, named_evidence=True):
    """rename_refs maps from the repo state: each migrated folder's AGENTS.md, and its CLAUDE.md once gone, to its
    CONTEXT.md. moves adds the folders a dry run plans, as they will be. A rerun finds the folders an earlier run moved."""
    maps, seen = [], set()
    planned = {m.folder: m for m in moves}
    for folder in sorted(set(_contract_folders(root)) | set(planned)):
        if folder in seen or _skip_folder(root, folder, scope, write_once, named_evidence):
            continue
        seen.add(folder)
        base = os.path.join(root, *folder.split('/'))
        m = planned.get(folder)
        if m is None and os.path.lexists(os.path.join(base, 'AGENTS.md')):
            continue
        maps.append((folder + '/AGENTS.md', folder + '/' + CONTRACT))
        claude_gone = (m.stub in REMOVED_STUBS) if m and m.claude is not None else not os.path.lexists(os.path.join(base, 'CLAUDE.md'))
        if claude_gone:
            maps.append((folder + '/CLAUDE.md', folder + '/' + CONTRACT))
    return maps


def _rewrite_regions(text, rel, maps):
    """(new text, references rewritten outside the sdlc block, references inside it). setup refreshes a block, so
    its bytes stay."""
    import rename_refs
    found = find_block(text)
    if found.status == 'malformed':
        return text, 0, 0
    if found.status == 'block':
        lines = _split_keep(text)
        parts = [''.join(lines[:found.block.start]), ''.join(lines[found.block.start:found.block.end + 1]),
                 ''.join(lines[found.block.end + 1:])]
    else:
        parts = [text, '', '']
    counts = []
    for k in range(3):
        t, n = rename_refs.rewrite_tokens(parts[k], [m for m in maps if m[0] in parts[k]])  # a token holds its path
        if rel.endswith('.md'):
            t, n2 = rename_refs.rewrite_links(t, rel, maps, None)
            n += n2
        counts.append(n)
        if k != 1:
            parts[k] = t
    return ''.join(parts), counts[0] + counts[2], counts[1]


def _referrers(root, scope, maps, removed, rewrite):
    """[(path, count, what)] for every file citing a removed path (design Upgrade path step 3, rename_refs
    machinery). what: rewrite (Markdown outside a managed block, with --rewrite-refs), listed (the same without it),
    write-once, not Markdown, or managed block (setup refreshes it)."""
    import rename_refs
    files = set(p for p in rename_refs.tracked(root) if p.endswith(rename_refs.TEXT_SUFFIXES))
    files.update(f + '/' + CONTRACT for f in _contract_folders(root))
    out = []
    for rel in sorted(files - set(removed)):
        full = os.path.join(root, *rel.split('/'))
        if not os.path.isfile(full) or os.path.islink(full):
            continue
        text = rename_refs.read(root, rel)
        if text is None:
            continue
        _, outside, inside = _rewrite_regions(text, rel, maps)
        if not outside + inside:
            continue
        if _skip_file(root, rel, scope):
            what = 'write-once'
        elif not rel.endswith('.md'):
            what = 'not Markdown'
        elif not outside:
            what = 'managed block'
        else:
            what = 'rewrite' if rewrite else 'listed'
        out.append((rel, outside + inside, what))
    return out


def _links_to(full, target):
    """True when full is a symbolic link that resolves to target."""
    return os.path.islink(full) and os.path.realpath(full) == os.path.realpath(target)


def _edited_root(root, maps):
    """A refusal when the root AGENTS.md holds a managed block edited by hand (upsert row 4) that links a file the
    migration removes or removed: the refresh leaves such a block, so its links would dangle (T-0931). None otherwise."""
    full = os.path.join(root, 'AGENTS.md')
    if not os.path.isfile(full) or os.path.islink(full):
        return None
    found = find_block(_read(full))
    if found.status != 'block' or digest(found.block.text) == found.block.digest:
        return None
    gone = sorted(_link_set(found.block.text, '') & {src for src, _ in maps})
    if not gone:
        return None
    return ('AGENTS.md: the managed block was edited by hand and links %s, which the move removes; restore the block '
            'or run onboard.py setup --force, then rerun' % ', '.join(gone))


def _migrate_plan(root, layout, scope, write_once=True, follow_links=True, named_evidence=True):
    """(moves, skipped, refusals) before anything is written."""
    v2 = layout._replace(contracts=(CONTRACT,))
    folders = sorted({p.rpartition('/')[0] for p in _entry_paths(root, False)
                      if p.endswith('/AGENTS.md') and (p == 'docs/AGENTS.md' or _below(p, 'docs'))},
                     key=lambda f: (-f.count('/'), f))
    moves, skipped, refusals = [], [], []
    todo = []
    for folder in folders:
        why = _skip_folder(root, folder, scope, write_once, named_evidence)
        if why:
            skipped.append((folder, why))
        else:
            todo.append(folder)
    model = build_model(root, v2, list_documents(root))
    model = model._replace(contracts=model.contracts | {f[len('docs/'):] for f in todo if f != 'docs'})
    render = render_templates(model)
    for folder in todo:
        agents = folder + '/AGENTS.md'
        names = _contract_names(root, folder)
        clash = [n for n in names if n != CONTRACT]
        if clash:
            refusals.append('%s: %s/%s case-folds to %s; rename it by hand' % (folder, folder, clash[0], CONTRACT))
            continue
        full = os.path.join(root, *agents.split('/'))
        if os.path.islink(full):
            refusals.append('%s: %s is a symbolic link; move it by hand' % (folder, agents))
            continue
        old = _read(full)
        found = find_block(old)
        if found.status == 'malformed':
            refusals.append('%s: %s has a malformed block (%s); fix its markers by hand' % (folder, agents, found.reason))
            continue
        tmpl = render.get(folder + '/' + CONTRACT)
        if tmpl is not None and not _frozen(layout.frozen, folder + '/' + CONTRACT):
            region, source = wrap_block(tmpl.block, tmpl.version), 'v2 block'
        else:
            region = _old_region(old)
            source = 'old block kept for its writer' if region else 'no block'
        claude_full = os.path.join(root, *folder.split('/'), 'CLAUDE.md')
        if follow_links and _links_to(claude_full, full):
            moves.append(Move(folder, old, region, source, CONTRACT in names, '', 'link'))
            continue
        claude = _read(claude_full) if os.path.isfile(claude_full) and not os.path.islink(claude_full) else None
        moves.append(Move(folder, old, region, source, CONTRACT in names, claude,
                          _stub_kind(claude) if claude is not None else None))
    return moves, skipped, refusals


TYPED_SECTION = '## Typed folder files'
TYPED_DECLARATION = '\n' + TYPED_SECTION + '\n\n' + ''.join('- %s\n' % n for n in TYPED_EXTRA)
SDLC_ROUTERS = ('.sdlc', '.sdlc/tickets')  # the router and, under `ticket_root: tickets`, its procedures folder
SDLC_PAIRS = ('.sdlc/messages', '.sdlc/messages/new', '.sdlc/messages/read', '.sdlc/messages/done', '.sdlc/supervisor',
              '.sdlc/work', '.sdlc/notes')  # the last two are the v1 `layout: topics` pairs (T-1009)
TOPIC_PAIRS = ('.sdlc/work', '.sdlc/notes')
PATH_TOKEN = re.compile(r'[^\s`\'"()\[\]<>]*(?:AGENTS|CLAUDE)\.md')
Carry = collections.namedtuple('Carry', 'folder old carried there claude stub')
Carry.__doc__ = ('One .sdlc router folder (T-0996). old: its AGENTS.md text. carried: the text outside the managed block. '
                 'there: that text is already outside the CONTEXT.md block (or empty). claude, stub: as Move.')
Pair = collections.namedtuple('Pair', 'folder agents claude stub')
Pair.__doc__ = ('One generated .sdlc pair (the mailbox, a mailbox stage, the watcher; T-0996). agents: AGENTS.md is on '
                'disk. claude, stub: as Move.')


def _declare(root):
    """Write `## Folder contracts` / `- CONTEXT.md` (under an existing heading, else appended) and `## Typed folder
    files` with INDEX.md, INSTRUCTIONS.md and CONTRIBUTING.md (T-0996; the missing names under an existing heading, else
    the section appended) into docs/layout.md. True when it wrote. Every reader (declared(parse_layout),
    roots.contracts_declared, roots.typed_declared) must agree after."""
    import roots
    full = os.path.join(root, 'docs', 'layout.md')
    text = new = _read(full)
    nl = _newline(text)
    if not declared(_parse_layout_text(text, full)):
        lines = _split_keep(text)
        for i, (line, fenced) in enumerate(scan_lines(text)):
            if not fenced and line.strip() == FOLDER_CONTRACTS:
                head = lines[i] if lines[i].endswith('\n') else lines[i] + nl
                new = ''.join(lines[:i]) + head + '- ' + CONTRACT + nl + ''.join(lines[i + 1:])
                break
        else:
            new = _append_region(text, '\n' + FOLDER_CONTRACTS + '\n\n- ' + CONTRACT + '\n')
    if not roots.typed_declared_text(new):
        lines, at, section, have = _split_keep(new), None, False, set()
        for i, (line, fenced) in enumerate(scan_lines(new)):
            if fenced:
                continue
            if line.startswith('#'):
                section = bool(roots.TYPED_SECTION_RE.fullmatch(line.rstrip()))
                at = i if section and at is None else at
            elif section and roots.contract_line_name(line):
                have.add(roots.contract_line_name(line))
        missing = [n for n in TYPED_EXTRA if n not in have]
        if at is None:
            new = _append_region(new, TYPED_DECLARATION)
        else:
            head = lines[at] if lines[at].endswith('\n') else lines[at] + nl
            new = ''.join(lines[:at]) + head + ''.join('- %s%s' % (n, nl) for n in missing) + ''.join(lines[at + 1:])
    if new == text:
        return False
    _write_atomic(root, LAYOUT_PATH, new)
    if not (declared(parse_layout(full)) and roots.contracts_declared(root) and roots.typed_declared(root)):
        raise SetupError('%s: the typed folder files declaration does not read back; fix it by hand' % LAYOUT_PATH)
    return True


def _index_plan(root, layout, scope, pending=None, write_once=True, named_evidence=True, trim=True):
    """[(folder, old CONTEXT.md text, {path: new text})] per docs folder (T-0996, design Typed folder files,
    Migration step 2) whose CONTEXT.md holds the sdlc Contents block and whose typed render has an INDEX.md there:
    the block moves to INDEX.md and CONTEXT.md keeps its text outside the block byte for byte; docs/ itself keeps its
    typed block and gains CONTRIBUTING.md too. Only onboard's own Contents block moves, so the work root's
    tickets.py block stays. pending: {folder: CONTEXT.md text} a dry run expects the docs pair moves to write.
    trim=False is the selftest's defect that leaves the blank line the block stood after (T-1003)."""
    pending = pending or {}
    render = render_templates(build_model(root, layout._replace(contracts=(CONTRACT,), typed=True),
                                          list_documents(root)))
    out = []
    for folder in sorted(set(_contract_folders(root)) | set(pending), key=lambda f: (-f.count('/'), f)):
        index = folder + '/' + TYPED_INDEX
        if (_skip_folder(root, folder, scope, write_once, named_evidence) or index not in render
                or _frozen(layout.frozen, index)):
            continue
        path = folder + '/' + CONTRACT
        full = os.path.join(root, *path.split('/'))
        if folder not in pending and os.path.islink(full):
            continue
        old = pending[folder] if folder in pending else _read(full)
        found = find_block(old)
        if found.status != 'block' or CONTENTS not in _split_keep(found.block.text):
            continue
        files = collections.OrderedDict()
        if path in render and not render[path].create_only:
            files[path] = _replace_region(old, found.block, wrap_block(render[path].block, render[path].version))
        else:
            files[path] = _trim_eof(_outside(old)) if trim else _outside(old)
        for name in (TYPED_INDEX, 'CONTRIBUTING.md'):
            q = folder + '/' + name
            if q in render and not _frozen(layout.frozen, q):
                c = _entry_change(root, q, render[q], REAL, False)
                files[q] = c.new if c.new is not None else c.old
        out.append((folder, old, files))
    return out


def _trim_eof(text):
    """text without the blank lines at its end (T-1003): removing a block that ended a file leaves the blank line
    that stood before it, which git diff --check reports. An empty or all-blank text stays empty."""
    lines = _split_keep(text)
    while lines and not lines[-1].strip():
        lines.pop()
    return ''.join(lines)


def _verify_index(folder, old, files, foreign=True, check_hash=True, check_links=True):
    """Problems with a Contents move (T-0996): CONTEXT.md does not keep the text outside its old block, or a link
    target of the old CONTEXT.md none of the typed files links. A child's CONTEXT.md counts as linked through its
    INDEX.md, which the typed set links in its place."""
    path = folder + '/' + CONTRACT
    problems = []
    if check_hash and (digest(_carry_key(_trim_eof(_outside(old, foreign))))
                       != digest(_carry_key(_trim_eof(_outside(files[path], foreign))))):
        problems.append('%s does not keep the text outside its old block' % path)
    if check_links:
        have = set()
        for text in files.values():
            have |= _link_set(text or '', folder)
        for p in sorted(_link_set(old, folder)):
            holder, alias = posixpath.dirname(p), None
            if p.endswith('/' + CONTRACT):
                alias = p[:-len(CONTRACT)] + TYPED_INDEX
            if p in have or alias in have or (holder != folder and ({posixpath.join(holder, CONTRACT),
                                                                     posixpath.join(holder, TYPED_INDEX)} & have)):
                continue
            problems.append('the typed files do not link %s' % p)
    return problems


def _known_refs(root, text, folder):
    """text with each AGENTS.md or CLAUDE.md path token (relative to folder) whose file is gone but whose sibling
    CONTEXT.md exists renamed to that CONTEXT.md, roots.router_target's rule (T-0996). A carry an earlier move made
    (T-0930 carried `## Other records` into .sdlc/CONTEXT.md and later renamed its `evals/AGENTS.md` reference) reads
    as already there; any other difference does not."""
    def swap(m):
        tok = m.group(0)
        p = posixpath.normpath(posixpath.join(folder, tok))
        full = os.path.join(root, *p.split('/'))
        if not os.path.lexists(full) and os.path.isfile(os.path.join(os.path.dirname(full), CONTRACT)):
            return tok[:-len('AGENTS.md')] + CONTRACT
        return tok
    return PATH_TOKEN.sub(swap, text)


def _carried_in(root, carried, ctx, folder, known=True):
    """True when carried is empty or already sits in ctx outside its block, verbatim or as _known_refs reads it."""
    if not carried.strip():
        return True
    if ctx is None:
        return False
    there = _outside(ctx)
    return carried in there or (known and _known_refs(root, carried, folder) in there)


def _carry_into(ctx, carried):
    """ctx with carried inserted just above its managed block (appended when it has none); ctx None: carried alone."""
    if ctx is None:
        return carried
    c = carried if carried.endswith('\n') else carried + '\n'
    found = find_block(ctx)
    if found.status != 'block':
        return _append_region(ctx, c)
    lines = _split_keep(ctx)
    return ''.join(lines[:found.block.start]) + c + ''.join(lines[found.block.start:])


def _claude_plan(root, folder):
    """(claude text or None, stub kind) for folder's CLAUDE.md: '' and link when it is a symbolic link."""
    full = os.path.join(root, *folder.split('/'), 'CLAUDE.md')
    if os.path.islink(full):
        return '', 'link'
    if os.path.isfile(full) and not os.path.islink(full):
        text = _read(full)
        return text, _stub_kind(text)
    return None, None


def _sdlc_plan(root, known=True, topics=True):
    """(carries, pairs, refusals) for the .sdlc/ folders (T-0996, Migration steps 3 and 4); empty without project settings."""
    carries, pairs, refusals = [], [], []
    if not settings_file(root):
        return carries, pairs, refusals
    for folder in SDLC_ROUTERS:
        full = os.path.join(root, *folder.split('/'), 'AGENTS.md')
        if not os.path.lexists(full):
            continue
        if os.path.islink(full):
            refusals.append('%s: %s/AGENTS.md is a symbolic link; move it by hand' % (folder, folder))
            continue
        old = _read(full)
        ctx_full = os.path.join(root, *folder.split('/'), CONTRACT)
        ctx = _read(ctx_full) if os.path.isfile(ctx_full) else None
        bad = [(n, t) for n, t in (('AGENTS.md', old), (CONTRACT, ctx)) if t is not None
               and find_block(t).status == 'malformed']
        if bad:
            refusals.append('%s: %s/%s has a malformed block (%s); fix its markers by hand'
                            % (folder, folder, bad[0][0], find_block(bad[0][1]).reason))
            continue
        carried = _outside(old)
        claude, stub = _claude_plan(root, folder)
        carries.append(Carry(folder, old, carried, _carried_in(root, carried, ctx, folder, known), claude, stub))
    for folder in SDLC_PAIRS:
        if not topics and folder in TOPIC_PAIRS:
            continue
        base = os.path.join(root, *folder.split('/'))
        agents = os.path.join(base, 'AGENTS.md')
        if not (os.path.lexists(agents) or os.path.lexists(os.path.join(base, 'CLAUDE.md'))):
            continue
        claude, stub = _claude_plan(root, folder)
        pairs.append(Pair(folder, os.path.lexists(agents), claude, stub))
    return carries, pairs, refusals


STUB_NOTES = {'stub': 'stub: removed', 'text': 'other text: kept, import removed', 'none': 'no import: kept',
              'link': 'symbolic link: removed'}


def _drop_claude(root, folder, claude, stub, out, err, stub_only=True, report_kept=True):
    """Upgrade path step 4's CLAUDE.md rule: a stub or a symbolic link is removed, other text keeps all but its
    @AGENTS.md import (reported), a file with no import is kept."""
    if claude is None:
        return
    path = folder + '/CLAUDE.md'
    if stub in REMOVED_STUBS or (stub == 'text' and not stub_only):
        os.remove(os.path.join(root, *path.split('/')))
        out.write('removed %s\n' % path)
    elif stub == 'text':
        _write_atomic(root, path, _strip_import(claude))
        if report_kept:
            err.write(KEPT_TEXT % path)
    else:
        err.write('kept %s: it imports no AGENTS.md\n' % path)


def _regenerate_sdlc(root):
    """Migration step 6 (T-0996): the .sdlc/ router files through tickets.write_router, which writes INSTRUCTIONS.md
    in a typed repo, and the mailbox entry files, as tickets.py roadmap writes them; the work root's files alone when the
    state root holds nothing for git (T-1338). False without project settings."""
    import pathlib
    import tickets  # function-local: tickets.py imports this module at its top level
    import messages
    if not settings_file(root):
        return False
    state = pathlib.Path(root, '.sdlc')
    try:
        tickets.router_preflight(state)
        tickets.write_router(state, tickets.load(tickets.layout_paths(state).tickets))
    except tickets.Fail as e:
        raise SetupError('could not regenerate the .sdlc/ router files: %s' % e)
    if not roots.local_state(state):  # T-1338
        messages.write_entries(str(state / 'messages'))
    return True


def _migrate(root, apply=False, rewrite_refs=False, paths=(), out=None, err=None, hook=None, tamper=None,
             dry_writes=False, check_hash=True, check_links=True, stop_on_mismatch=True, declare_first=False,
             foreign=True, stub_only=True, tail_always=True, refresh=True, write_once=True, edited_root=True,
             follow_links=True, report_kept=True, check_carry=True, known=True, named_evidence=True, trim=True,
             name_evidence=True, topics=True):
    """migrate-context. The keyword switches after tamper exist only for the selftest's defective variants; hook
    (step, folder) runs after each step, and tamper(key, text) alters a text before it is written: key is the folder
    for a docs pair copy, `index:<path>` for a typed docs file, `carry:<folder>` for a .sdlc/ carry."""
    out, err = out or sys.stdout, err or sys.stderr
    hook = hook or (lambda step, folder: None)
    tamper = tamper or (lambda key, text: text)
    named = set()
    for p in paths:
        q = _norm(p).rstrip('/')
        if q.rsplit('/', 1)[-1] in ('AGENTS.md', 'CLAUDE.md', CONTRACT):
            q = q.rpartition('/')[0]
        if not (q == 'docs' or _below(q, 'docs')):
            err.write('onboard.py migrate-context: --path %s is not under docs/\n' % p)
            return 2
        named.add(q)
    layout_full = os.path.join(root, 'docs', 'layout.md')
    if not os.path.isfile(layout_full):
        err.write('onboard.py migrate-context: %s is missing; run onboard.py setup --init first\n' % LAYOUT_PATH)
        return 1
    try:
        layout = parse_layout(layout_full)
        scope = _scope(root, layout, named)
        moves, skipped, refusals = _migrate_plan(root, layout, scope, write_once, follow_links, named_evidence)
        removed = [m.folder + '/AGENTS.md' for m in moves] + [m.folder + '/CLAUDE.md' for m in moves
                                                              if m.stub in REMOVED_STUBS
                                                              or (m.stub == 'text' and not stub_only)]
        maps = _ref_maps(root, scope, moves, write_once, named_evidence)
        refs = _referrers(root, scope, maps, removed, rewrite_refs)
        edited = _edited_root(root, maps) if edited_root else None
        if edited:
            refusals.append(edited)
        pending = {m.folder: (_append_region(_outside(m.old, foreign), m.region) if m.region else _outside(m.old, foreign))
                   for m in moves if not m.exists}
        indexes = _index_plan(root, layout, scope, pending, write_once, named_evidence, trim)
        carries, pairs, sdlc_refusals = _sdlc_plan(root, known, topics)
        refusals.extend(sdlc_refusals)
    except LayoutError as e:
        err.write('%s:%d: %s\n' % (LAYOUT_PATH, e.line, e.reason))
        return 1
    except (SetupError, OSError, UnicodeDecodeError) as e:
        err.write('onboard.py migrate-context: %s\n' % e)
        return 1
    write = apply or dry_writes
    out.write('migrate-context: %s\n%s\n' % ('apply' if write else 'dry run; nothing written', MIN_VERSION_LINE))
    for m in moves:
        claude = '' if m.claude is None else ' + %s/CLAUDE.md (%s)' % (m.folder, {
            'stub': 'stub: removed', 'text': 'other text: kept, import removed', 'none': 'no import: kept',
            'link': 'symbolic link to AGENTS.md: removed'}[m.stub])
        carried = _outside(m.old, foreign)
        out.write('move %s: %s/AGENTS.md%s -> %s/%s%s\n' % (m.folder, m.folder, claude, m.folder, CONTRACT,
                                                           ' (exists: verified, not rewritten)' if m.exists else ''))
        out.write('  carry %d bytes sha256:%s; %s\n' % (len(carried.encode('utf-8', 'surrogateescape')),
                                                       digest(_carry_key(carried)), m.source))
    for folder, old, files in indexes:
        out.write('index %s: the Contents block of %s/%s -> %s; %s/%s keeps the text outside it\n'
                  % (folder, folder, CONTRACT, ', '.join(p for p in files if not p.endswith('/' + CONTRACT)),
                     folder, CONTRACT))
    for c in carries:
        claude = '' if c.claude is None else ' + %s/CLAUDE.md (%s)' % (c.folder, STUB_NOTES[c.stub])
        out.write('move %s: %s/AGENTS.md%s -> %s/%s\n' % (c.folder, c.folder, claude, c.folder, CONTRACT))
        out.write('  carry %d bytes sha256:%s; %s\n' % (
            len(c.carried.encode('utf-8', 'surrogateescape')), digest(_carry_key(c.carried)),
            'already in %s/%s' % (c.folder, CONTRACT) if c.there else 'above the %s/%s block' % (c.folder, CONTRACT)))
    for pr in pairs:
        what = ['%s/AGENTS.md (generated: removed)' % pr.folder] if pr.agents else []
        if pr.claude is not None:
            what.append('%s/CLAUDE.md (%s)' % (pr.folder, STUB_NOTES[pr.stub]))
        out.write('remove %s: %s; %s/%s holds its procedures\n' % (pr.folder, ' + '.join(what), pr.folder, CONTRACT))
    for folder, why in skipped:
        if why == EVIDENCE_SKIP and name_evidence:  # T-1003: docs_check.py reports the pair (D-18) until it moves
            why += '; docs_check.py reports its pair (D-18) until it moves: onboard.py migrate-context --apply --path %s' % folder
        out.write('skip %s: %s\n' % (folder, why))
    for rel, n, what in refs:
        out.write('referrer %s (%d): %s\n' % (rel, n, what))
    import roots
    if not roots.typed_declared(root):
        out.write('declare %s: %s / - %s, %s\n' % (LAYOUT_PATH, FOLDER_CONTRACTS, CONTRACT, TYPED_SECTION))
    if settings_file(root):
        out.write('regenerate .sdlc/: tickets.write_router writes %s and INSTRUCTIONS.md\n' % CONTRACT)
    if refusals:
        for r in refusals:
            err.write('refuse %s\n' % r)
        err.write('onboard.py migrate-context: nothing written\n')
        return 1
    if not write:
        return 0
    status = 0
    try:
        if declare_first:
            _declare(root)
        for m in moves:
            target = m.folder + '/' + CONTRACT
            if not m.exists:
                carried = _outside(m.old, foreign)
                text = _append_region(carried, m.region) if m.region else carried
                _write_atomic(root, target, tamper(m.folder, text))
                out.write('copied %s\n' % target)
            hook('copied', m.folder)
            problems = _verify(m.old, _read(os.path.join(root, *target.split('/'))), m.folder, foreign,
                               check_hash, check_links)
            if problems:
                for p in problems:
                    err.write('verify %s: %s\n' % (target, p))
                if stop_on_mismatch:
                    err.write('onboard.py migrate-context: stopped; %s/AGENTS.md and %s are both kept\n'
                              % (m.folder, target))
                    return 1
                status = 1
            _drop_claude(root, m.folder, m.claude, m.stub, out, err, stub_only, report_kept)
            os.remove(os.path.join(root, *m.folder.split('/'), 'AGENTS.md'))
            out.write('removed %s/AGENTS.md\n' % m.folder)
            hook('removed', m.folder)
        if not moves and not tail_always:
            return status
        # T-0996 step 2: each Contents block moves to INDEX.md; CONTEXT.md is rewritten only after the move verifies.
        for folder, old, files in _index_plan(root, layout, scope, None, write_once, named_evidence, trim):
            target = folder + '/' + CONTRACT
            new = dict(files)
            for p, text in files.items():
                if p == target:
                    new[p] = tamper('index:' + p, text)
                elif text is not None:
                    full = os.path.join(root, *p.split('/'))
                    if not (os.path.isfile(full) and _read(full) == text):
                        _write_atomic(root, p, tamper('index:' + p, text))
                        out.write('wrote %s\n' % p)
                    new[p] = _read(full)
            problems = _verify_index(folder, old, new, foreign, check_hash, check_links)
            if problems:
                for p in problems:
                    err.write('verify %s: %s\n' % (target, p))
                if stop_on_mismatch:
                    err.write('onboard.py migrate-context: stopped; %s keeps its Contents block\n' % target)
                    return 1
                status = 1
            _write_atomic(root, target, new[target])
            out.write('moved the Contents block of %s\n' % target)
            hook('indexed', folder)
        # T-0996 step 3: the .sdlc/ forwarders; their text outside the block is carried once, verified, then removed.
        carries, pairs, refusals = _sdlc_plan(root, known, topics)
        if refusals:
            for r in refusals:
                err.write('refuse %s\n' % r)
            return 1
        for c in carries:
            target = c.folder + '/' + CONTRACT
            full = os.path.join(root, *target.split('/'))
            if not c.there:
                _write_atomic(root, target, tamper('carry:' + c.folder,
                                                   _carry_into(_read(full) if os.path.isfile(full) else None, c.carried)))
                out.write('carried %s/AGENTS.md into %s\n' % (c.folder, target))
            hook('carried', c.folder)
            now = _read(full) if os.path.isfile(full) else None
            if check_carry and not _carried_in(root, c.carried, now, c.folder, known):
                err.write('verify %s: the text outside the %s/AGENTS.md block is not there\n' % (target, c.folder))
                err.write('onboard.py migrate-context: stopped; %s/AGENTS.md and %s are both kept\n' % (c.folder, target))
                return 1
            _drop_claude(root, c.folder, c.claude, c.stub, out, err, stub_only, report_kept)
            os.remove(os.path.join(root, *c.folder.split('/'), 'AGENTS.md'))
            out.write('removed %s/AGENTS.md\n' % c.folder)
            hook('removed', c.folder)
        # Step 4: a generated pair goes once its CONTEXT.md holds the procedures; one without waits for step 6.
        later = []
        for pr in pairs:
            if not os.path.isfile(os.path.join(root, *pr.folder.split('/'), CONTRACT)):
                later.append(pr)
                continue
            _remove_pair(root, pr, out, err, stub_only, report_kept)
        if rewrite_refs:
            maps = _ref_maps(root, scope, (), write_once, named_evidence)
            for rel, _, what in _referrers(root, scope, maps, (), True):
                if what == 'rewrite':
                    text = _read(os.path.join(root, *rel.split('/')))
                    _write(root, rel, _rewrite_regions(text, rel, maps)[0])
                    out.write('rewrote %s\n' % rel)
        hook('rewritten', None)
        if not declare_first and _declare(root):
            out.write('declared %s: %s / - %s, %s\n' % (LAYOUT_PATH, FOLDER_CONTRACTS, CONTRACT, TYPED_SECTION))
        hook('declared', None)
        if _regenerate_sdlc(root):
            out.write('regenerated the .sdlc/ router files\n')
        hook('regenerated', None)
        for pr in later:
            if pr.folder == '.sdlc/supervisor':
                import supervisor
                supervisor.write_entry_files(os.path.join(root, '.sdlc', 'supervisor'))
            if not os.path.isfile(os.path.join(root, *pr.folder.split('/'), CONTRACT)):
                err.write('kept %s: no %s was written there\n' % (
                    ' and '.join(p for p, there in ((pr.folder + '/AGENTS.md', pr.agents),
                                                    (pr.folder + '/CLAUDE.md', pr.claude is not None)) if there),
                    CONTRACT))
                status = 1
                continue
            _remove_pair(root, pr, out, err, stub_only, report_kept)
        if refresh:
            for c in plan(root):
                for note in c.notes:
                    err.write(note + '\n')
                typed_new = (c.old is None and c.action == 'create' and _below(c.path, 'docs')
                             and c.path.rsplit('/', 1)[-1] in TYPED_EXTRA)
                if (is_refresh(c) or typed_new) and _changed(c):
                    _write(root, c.path, c.new)
                    out.write('%s %s\n' % ('created' if c.old is None else 'updated', c.path))
            if refresh_routes(root, err):
                out.write('updated %s: %s\n' % (ROUTES_PATH, ROUTES_HEADING))
    except LayoutError as e:
        err.write('%s:%d: %s\n' % (LAYOUT_PATH, e.line, e.reason))
        return 1
    except (SetupError, OSError) as e:
        err.write('onboard.py migrate-context: %s\n' % e)
        return 1
    return status


def _remove_pair(root, pr, out, err, stub_only=True, report_kept=True):
    """Remove a generated .sdlc pair (Migration step 4): AGENTS.md whole, CLAUDE.md under the stub rule."""
    _drop_claude(root, pr.folder, pr.claude, pr.stub, out, err, stub_only, report_kept)
    if pr.agents:
        os.remove(os.path.join(root, *pr.folder.split('/'), 'AGENTS.md'))
        out.write('removed %s/AGENTS.md\n' % pr.folder)


def run_migrate(root, apply=False, rewrite_refs=False, paths=(), out=None, err=None):
    """migrate-context: print the plan per folder (dry run) or, with apply, copy, verify and remove per folder, then
    declare the typed folder files, regenerate the .sdlc/ files and refresh the managed blocks and the routes block.
    Returns the exit status."""
    return _migrate(root, apply, rewrite_refs, paths, out, err)


# ---------------------------------------------------------------- remove (T-1062)

def _remove_paths(root):
    """The files setup manages that remove reads, relative to root in posix form and sorted: every plan() target
    (entry files, files written once, folder contracts), the root AGENTS.md (its routes block) and the .sdlc/ router
    files tickets.py roadmap writes. Never listed: docs/layout.md, .sdlc/config, the settings files, a path inside a
    ticket folder (a subfolder of the ticket root), the per-checkout folders (ROUTE_SKIP) and a git-ignored path."""
    paths = {c.path for c in plan(root, REAL._replace(preflight=False)) if c.path != LAYOUT_PATH}
    paths.add(ROUTES_PATH)
    paths.update(c.path for c in _sdlc_changes(root, REAL, existing=True))
    tickets_root = _sdlc_paths(root)[3]
    keep = sorted(p for p in paths if p != SDLC_CONFIG_PATH and not p.startswith(ROUTE_SKIP)
                  and not (tickets_root and p.startswith(tickets_root) and '/' in p[len(tickets_root):]))
    if not keep:
        return keep
    r = subprocess.run(['git', '-C', root, 'check-ignore', '--stdin', '-z'], input='\0'.join(keep).encode('utf-8'),
                       stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    ignored = set(r.stdout.decode('utf-8', 'surrogateescape').split('\0')) if r.returncode == 0 else set()
    return [p for p in keep if p not in ignored]


def _strip_blocks(text, separator=True, force=False, check_hash=True):
    """('none', text), ('strip', the text without its sdlc managed block and routes block), ('malformed', reason) or
    ('edited', reason), the markers read as setup reads them (find_block, _find_routes: whole lines outside code
    fences). A block whose text no longer matches the hash on its start marker was edited by hand and is kept unless
    force. The blank line setup puts before an appended routes block goes with a routes block that ends the file.
    separator=False and check_hash=False exist only for the selftest's defective variants."""
    found = find_block(text)
    if found.status == 'malformed':
        return 'malformed', found.reason
    status, at = _find_routes(text)
    if status == 'malformed':
        return 'malformed', at
    lines, drop = _split_keep(text), set()
    if check_hash and not force:
        if found.status == 'block' and digest(found.block.text) != found.block.digest:
            return 'edited', 'the managed block was edited by hand'
        if status == 'block' and routes_edited(lines, at):
            return 'edited', 'the routes block was edited by hand'
    for name, region in (('managed', found.block and (found.block.start, found.block.end)), ('routes', at)):
        if region and holds_settings(lines, *region):
            return 'malformed', 'the %s block: %s' % (name, HOLDS_NOTE)
    if found.status == 'block':
        drop.update(range(found.block.start, found.block.end + 1))
    if status == 'block':
        start, end = at
        if drop & set(range(start, end + 1)):
            return 'malformed', 'the routes block overlaps the managed block'
        drop.update(range(start, end + 1))
        if separator and end == len(lines) - 1 and start > 0 and start - 1 not in drop and not lines[start - 1].strip():
            drop.add(start - 1)
    if not drop:
        return 'none', text
    return 'strip', ''.join(line for i, line in enumerate(lines) if i not in drop)


def _strip_any_marker(text, force=False):
    """Selftest defect: strips every sdlc marker line outside code fences and never reports a malformed block."""
    keep = [ln for ln, (_, fenced) in zip(_split_keep(text), scan_lines(text))
            if fenced or not ln.strip().startswith((START_PREFIX, END_PREFIX, ROUTES_START_PREFIX, ROUTES_END))]
    return ('strip', ''.join(keep)) if len(keep) != len(_split_keep(text)) else ('none', text)


def _prune(root, path):
    """Remove each parent folder of path, deepest first, that is left empty; stop at the first that is not."""
    parts = path.split('/')[:-1]
    while parts:
        folder = os.path.join(root, *parts)
        try:
            os.rmdir(folder)
        except OSError:
            return
        parts.pop()


def _remove(root, yes=False, out=None, err=None, force=False, strip=_strip_blocks, write_dry=False, delete=True):
    """remove: strip the sdlc managed block and the routes block from each file setup manages (_remove_paths). A file
    left with nothing but whitespace is deleted, with the folders that delete empties. A malformed block is reported
    on stderr and its file left unchanged (exit 1), and so is a block edited by hand unless force. Without yes it prints
    what it would do and writes nothing.
    strip, write_dry and delete exist only for the selftest's defective variants."""
    out, err = out or sys.stdout, err or sys.stderr
    try:
        paths = _remove_paths(root)
    except LayoutError as e:
        err.write('%s:%d: %s\n' % (LAYOUT_PATH, e.line, e.reason))
        return 1
    except (SetupError, OSError) as e:
        err.write('onboard.py: %s\n' % e)
        return 1
    status = 0
    for path in paths:
        full = os.path.join(root, *path.split('/'))
        if os.path.islink(full):
            err.write('skipped %s: symbolic link; left unchanged\n' % path)
            continue
        if not os.path.isfile(full):
            continue
        kind, new = strip(_read(full), force=force)
        if kind == 'malformed':
            err.write('malformed %s: %s; left unchanged\n' % (path, new))
            status = 1
            continue
        if kind == 'edited':
            err.write('edited %s: %s; left unchanged (--force strips it)\n' % (path, new))
            status = 1
            continue
        if kind == 'none':
            continue
        gone = delete and not new.strip()
        if not (yes or write_dry):
            out.write('would %s %s\n' % ('delete' if gone else 'strip', path))
            continue
        try:
            if gone:
                os.remove(full)
                _prune(root, path)
            else:
                _write(root, path, new)
        except OSError as e:
            err.write('onboard.py: %s\n' % e)
            return 1
        out.write('%s %s\n' % ('deleted' if gone else 'stripped', path))
    if settings_file(root) == ROUTES_PATH:
        out.write('kept %s settings block: the settings are the project\'s; delete the block by hand if SDLC is gone for good\n' % ROUTES_PATH)
    if not yes:
        err.write('dry run: nothing written; --yes writes\n')
    return status


def run_remove(root, yes=False, out=None, err=None, force=False):
    """remove: take out what setup added (a dry run unless yes; force also strips a block edited by hand). Returns the
    exit status."""
    return _remove(root, yes, out, err, force)


# ---------------------------------------------------------------- move-state (T-1339)

MOVE_MIN = '1.22.0'  # the first plugin version that reads the settings block and the new places
MOVE_GUIDES = ('.sdlc/CONTEXT.md', '.sdlc/INSTRUCTIONS.md', '.sdlc/by-hand.md')  # each with a managed block; the text around it is the project's
OWN_IGNORE = ('.sdlc', '.sdlc/', '/.sdlc', '/.sdlc/')  # a .gitignore line for the whole folder

StatePlan = collections.namedtuple('StatePlan', 'agents config halfway known carried unknown ignore todo')
StatePlan.__doc__ = ('What move-state has to do. agents, config, ignore: the new text of AGENTS.md, .sdlc/config and .gitignore, None when it stays. '
                     'halfway: an earlier run stopped with the settings in both places. known: the tracked files that move or go. carried: '
                     '{file: its hand-written text}. unknown: what stays in .sdlc/, (path, in git). todo: one line per move.')


def _git_text(root, *args):
    r = subprocess.run(('git', '-C', root) + args, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if r.returncode:
        raise SetupError('git %s: %s' % (args[0], r.stderr.decode('utf-8', 'replace').strip()))
    return r.stdout.decode('utf-8', 'surrogateescape')


def _ignore_text(text):
    """The text of .gitignore with one line for all of .sdlc/ in place of the lines for parts of it. A checkout that merges the move has
    no .sdlc/.gitignore yet, so the project's own file must hide what lies there."""
    lines, nl = _split_keep(text), _newline(text)
    whole = any(line.strip() in OWN_IGNORE for line in lines)
    out = []
    for line in lines:
        if re.match(r'!?/?\.sdlc/.', line.strip()):
            if not whole:
                out.append('/.sdlc/' + nl)
                whole = True
        else:
            out.append(line)
    text = ''.join(out)
    return text if whole else _append_region(text, '/.sdlc/\n')


def _move_plan(root, skip=frozenset()):
    """The StatePlan of root. It reads the files themselves, since roots.read_config refuses while the settings are in both places. A
    project that cannot be moved is a SetupError. skip leaves out a rule and exists only for the selftest's defective variants."""
    import messages
    texts = []
    for path in (ROUTES_PATH, SDLC_CONFIG_PATH):
        full = os.path.join(root, *path.split('/'))
        if os.path.islink(full) and 'link' not in skip:
            raise SetupError('%s is a symbolic link; put the file itself there first' % path)
        texts.append(_read(full) if os.path.isfile(full) else None)
    agents, config = texts
    tracked = set(filter(None, _git_text(root, 'ls-files', '-z', '--', '.sdlc').split('\0')))
    body = SETTINGS_HEADING + _carry_key((config or '').replace('\r\n', '\n'))
    try:
        at, halfway = roots.find_settings(agents or ''), False
        if at is None:
            if config is None:
                raise SetupError('there are no project settings, so there is nothing to move')
            new = settings_block(body) if not agents else _append_region(agents, ('\n' if agents.strip() else '') + settings_block(body))
            try:
                text = roots.settings_text(new, None)
            except roots.Broken as e:  # name the line of the file it is in now
                shift = roots.find_settings(new)[0] + SETTINGS_HEADING.count('\n')
                raise SetupError(re.sub(r'^%s:(\d+)' % re.escape(ROUTES_PATH), lambda m: '%s:%d' % (SDLC_CONFIG_PATH, int(m.group(1)) - shift), str(e)))
        else:
            new = None
            text = ''.join(_split_keep(agents)[at[0]:at[1] - 1]).replace('\r\n', '\n')
            halfway = text == body or 'both' in skip
            roots.settings_text(agents, None if halfway else config)
    except roots.Broken as e:
        raise SetupError('settings: %s' % e)
    if not roots.parse(text).work_root and 'work-root' not in skip:
        raise SetupError('the tickets are still in .sdlc/: run tickets.py migrate-work-root first')
    if not roots.typed_declared(root) and 'typed' not in skip:
        raise SetupError('docs/layout.md declares no typed folder files: run onboard.py migrate-context --apply first')
    parse_layout(os.path.join(root, *LAYOUT_PATH.split('/')))  # a fault in it would stop the last step
    if at is None and SDLC_CONFIG_PATH not in tracked and 'untracked' not in skip:
        raise SetupError('%s is not in git, so its settings are those of this machine alone: commit it first, or write the settings block by hand'
                         % SDLC_CONFIG_PATH)
    mail = {'.sdlc/messages/' + p.replace(os.sep, '/') for p, _ in messages.entry_files(os.path.join(root, '.sdlc', 'messages'))}
    known = sorted(p for p in tracked if p in MOVE_GUIDES or p == roots.OLD_LEDGER or p in mail)
    carried = {}
    for path in MOVE_GUIDES:
        there = os.path.join(root, *path.split('/'))
        if path not in known or not os.path.isfile(there):
            continue
        found = find_block(_read(there))
        if found.status == 'malformed' and 'malformed' not in skip:
            raise SetupError('%s: %s; fix its markers by hand' % (path, found.reason))
        if found.status == 'block' and digest(found.block.text) != found.block.digest and 'edited' not in skip:
            raise SetupError('%s: the managed block was edited by hand; move your lines out of the block, above its start marker' % path)
        text_there = _outside(_read(there))
        if text_there.strip():
            carried[path] = text_there
    loose = _git_text(root, 'ls-files', '-z', '-o', '--exclude-standard', '--directory', '--', '.sdlc').split('\0')
    unknown = [(p, True) for p in sorted(tracked - set(known) - {SDLC_CONFIG_PATH})]
    unknown += [(p, False) for p in sorted(filter(None, loose)) if p != SDLC_CONFIG_PATH and not p.startswith(ROUTE_SKIP)]
    if config is None and not known:  # a new project, or one where --finish has run
        return StatePlan(None, None, False, [], {}, unknown, None, [])
    lines = [re.fullmatch(r'\s*plugin_min\s*:\s*(\d+(?:\.\d+)*)\s*(?:#.*)?', x) for x in (text + body).splitlines()]
    least = max([MOVE_MIN] + [m.group(1) for m in lines if m], key=lambda v: [int(x) for x in v.split('.')])
    one = 'plugin_min: %s\n' % least
    home = os.path.relpath(str(roots.resolve_text(root, '.sdlc', text).tickets), root).replace(os.sep, '/')
    todo = []
    if new is not None:
        todo.append('move the settings of %s to the settings block of %s' % (SDLC_CONFIG_PATH, ROUTES_PATH))
    if config != one:
        todo.append('leave `%s` as the only line of %s' % (one.strip(), SDLC_CONFIG_PATH))
    for path in known:
        name = path.rsplit('/', 1)[-1]
        if path in carried:
            todo.append('move the hand-written lines of %s to %s/%s' % (path, home, name if name == 'by-hand.md' else CONTRACT))
        if path in (roots.OLD_LEDGER, '.sdlc/by-hand.md'):
            todo.append('move %s to %s/%s' % (path, home, name))
        else:
            todo.append('remove %s: %s' % (path, 'a mailbox command writes it again' if path in mail else 'the `sdlc:ticket` skill holds it'))
    ignore_full = os.path.join(root, '.gitignore')
    old = _read(ignore_full) if os.path.isfile(ignore_full) else ''
    ignore = _ignore_text(old)
    if ignore != old and 'ignore' not in skip:
        todo.append('write /.sdlc/ to .gitignore, in place of the lines for parts of it')
    if new is not None or halfway or _entry_refresh(root):
        todo.append('refresh the blocks of %s, which name the old places' % ROUTES_PATH)
    return StatePlan(new, one, halfway, known, carried, unknown, ignore, todo)


def _entry_refresh(root, err=None):
    """The Change of the managed block of the root AGENTS.md, or of its routes block, that setup would write now; None when both are current."""
    for c in plan(root) + [_routes_for(root, [])]:
        if c is not None and c.path == ROUTES_PATH:
            for note in c.notes if err else ():
                err.write(note + '\n')
            if is_refresh(c):
                return c
    return None


def _move_open(root, halfway, skip=frozenset()):
    """One line per lane, run and unread message that is open. The lane the command runs in is the move itself, with its own runs. Lanes, runs
    and mail are those of the main checkout and its worktrees."""
    import pathlib
    import time
    import lane_shared
    import messages
    import solo_run
    top = lane_shared.worktrees(root)[0]['path']
    found, own = [], []
    if not (halfway and lane_shared.samepath(root, top)):  # there no command has opened a lane since: each refuses settings in two places
        try:
            ctx = lane_shared.Ctx(root)
        except lane_shared.LaneError as e:
            raise SetupError(str(e))
        for d in lane_shared.discover(ctx):
            if not d['owner']:
                continue
            if lane_shared.samepath(d['path'], root) and 'own-lane' not in skip:
                own = d['tickets']
                continue
            if 'lane' not in skip:
                found.append('lane %s (%s): land or close it' % (d['lane'], d['path']))

    def mine(folder):
        if 'own-run' in skip:
            return False
        try:
            text = pathlib.Path(roots.ticket_dir(pathlib.Path(top, '.sdlc')), folder, 'handoff.md').read_text(encoding='utf-8')
        except (OSError, ValueError, roots.Fail):
            return False
        m = re.search(r'(?m)^id:\s*(\S+)', text)
        return bool(m) and m.group(1) in own
    for mark in sorted(pathlib.Path(top, '.sdlc', 'runtime', 'tasks').glob('*/*.running')):
        if 'run' not in skip and not mine(mark.parent.name):
            found.append('run %s of %s (%s)' % (mark.stem, mark.parent.name, mark))
    folder = solo_run._live_dir(top)  # a solo that runs as a sub-agent leaves only this
    for mark in sorted(folder.iterdir()) if folder is not None and folder.is_dir() and 'solo' not in skip else ():
        if time.time() - mark.stat().st_mtime < solo_run.LIVE_TTL:
            where = next((p.parent.name for p in pathlib.Path(top, '.sdlc', 'runtime', 'tasks').glob('*/*.dispatch.json')
                          if mark.name in p.read_text(encoding='utf-8', errors='replace')), None)
            if where is None or not mine(where):
                found.append('run solo of %s (%s)' % (where or 'an unknown ticket', mark))
    box = os.path.join(top, '.sdlc', 'messages')
    if 'mail' not in skip:
        found += ['unread message %s for %s' % (mid, who) for who in messages.receivers(box, 'new')
                  for mid in messages.message_ids(os.path.join(box, 'new', who))]
    return found


def _move_ledger(root, target):
    """The lines of both ledgers in the order of their time: the next full check starts at the last one, and a landing that began with the old
    settings still writes its line in the old place."""
    old, full = _read(os.path.join(root, *roots.OLD_LEDGER.split('/'))), os.path.join(root, *target.split('/'))
    new = _read(full) if os.path.isfile(full) else ''
    more = [x for x in _split_keep(_carry_key(old)) if x not in _split_keep(new)]
    if more:
        at = lambda line: (re.search(r'"at": "([^"]*)"', line) or ('', ''))[1]
        _write_atomic(root, target, ''.join(sorted(more + _split_keep(_carry_key(new) if new else ''), key=at)))


def _move_state(root, apply=False, finish=False, out=None, err=None, hook=None, skip=frozenset()):
    """move-state: move the project out of .sdlc/. Without apply it prints each move and writes nothing. finish removes the one-line
    .sdlc/config. Each step writes only what is missing, in an order that keeps the project's settings and records at every point, so a run
    that stopped is started again. hook(step) runs after each step; hook and skip exist only for the selftest."""
    out, err, hook = out or sys.stdout, err or sys.stderr, hook or (lambda step: None)
    try:
        p = _move_plan(root, skip)
        for path, held in p.unknown:
            out.write('stays %s: no file of SDLC%s\n' % (path, '; it stays in git, and git ignores a new file beside it' if held else
                                                       '; git ignores it after the move, unless you add it with git add -f'))
        if finish:
            if p.todo and 'unfinished' not in skip:
                raise SetupError('the move is not complete; run move-state --apply first: ' + '; '.join(p.todo))
            if _git_text(root, 'ls-files', '--', SDLC_CONFIG_PATH):
                _git_text(root, 'rm', '-q', '-f', '--', SDLC_CONFIG_PATH)
                out.write('removed %s; commit it\n' % SDLC_CONFIG_PATH)
            else:
                out.write('nothing to finish: %s is not there\n' % SDLC_CONFIG_PATH)
            return 0
        if not p.todo:
            out.write('nothing to move\n')
            return 0
        if not apply:
            for line in p.todo:
                out.write('would %s\n' % line)
        found = _move_open(root, p.halfway, skip)
        for line in found:
            err.write('open: %s\n' % line)
        if found:
            err.write('onboard.py move-state: nothing written; a project moves with no lane, run or unread message open\n')
            return 1
        if not apply:
            err.write('dry run: nothing written; --apply writes\n')
            if 'dry' not in skip:
                return 0
        if p.agents is not None:
            _write_atomic(root, ROUTES_PATH, p.agents)
            hook('settings')
        config = os.path.join(root, *SDLC_CONFIG_PATH.split('/'))
        if not os.path.isfile(config) or _read(config) != p.config:
            _write_atomic(root, SDLC_CONFIG_PATH, p.config)
            hook('one line')
        _git_text(root, 'add', '-f', '--', ROUTES_PATH, SDLC_CONFIG_PATH)  # each commit has the settings and the files of the new place
        hook('one line in git')
        home = _sdlc_paths(root)[3].rstrip('/')
        if roots.OLD_LEDGER in p.known and os.path.isfile(os.path.join(root, *roots.OLD_LEDGER.split('/'))):
            _move_ledger(root, home + '/' + roots.LEDGER)
            hook('ledger')
        for path, text in p.carried.items():
            target = home + '/' + ('by-hand.md' if path.endswith('/by-hand.md') else CONTRACT)
            full = os.path.join(root, *target.split('/'))
            now = _read(full) if os.path.isfile(full) else None
            if not _carried_in(root, text, now, home, known=False) or 'twice' in skip:
                _write_atomic(root, target, _carry_into(now, text))
            hook('lines of ' + path)
        if p.known:
            _regenerate_sdlc(root)
            hook('guidance')
            _git_text(root, 'add', '-f', '--', *(p for p in (home + '/' + n for n in (CONTRACT, 'by-hand.md', roots.LEDGER))
                                                 if os.path.isfile(os.path.join(root, *p.split('/')))))
            hook('new files in git')
        for path in p.known:
            _git_text(root, 'rm', '-q', '-f', '--', path)
            hook('removed ' + path)
        if 'ignore' not in skip:
            full = os.path.join(root, '.gitignore')
            if not os.path.isfile(full) or _read(full) != p.ignore:
                _write_atomic(root, '.gitignore', p.ignore)
                _git_text(root, 'add', '-f', '--', '.gitignore')
                hook('ignore')
        for notes in (err, None):  # the managed block, then the routes
            c = _entry_refresh(root, notes)
            if c is not None:
                _write_atomic(root, ROUTES_PATH, c.new)
                _git_text(root, 'add', '--', ROUTES_PATH)
                hook('entry')
    except LayoutError as e:
        err.write('%s:%d: %s\n' % (LAYOUT_PATH, e.line, e.reason))
        return 1
    except (SetupError, OSError, UnicodeError) as e:
        err.write('onboard.py move-state: %s\n' % e)
        return 1
    for line in p.todo:
        out.write('done: %s\n' % line)
    for line in settings_size(root):
        err.write(line + '\n')
    for what, text in [(ROUTES_PATH, roots.read_config(os.path.join(root, '.sdlc')))] + [(home + '/' + CONTRACT, t) for t in p.carried.values()]:
        for line in text.splitlines():
            if '.sdlc/' in line or '../' in line:
                err.write('check by hand: a moved line of %s names a path that may have changed: %s\n' % (what, line.strip()[:120]))
    out.write('Next: look at git diff --cached, commit, and update every machine, Codex too, to sdlc %s or later. Then run move-state --finish.\n' % MOVE_MIN)
    return 0


def run_move_state(root, apply=False, finish=False, out=None, err=None):
    """move-state (T-1339): the project leaves the tracked .sdlc/ folder. Returns the exit status."""
    return _move_state(root, apply, finish, out, err)


# ---------------------------------------------------------------- selftest

class GateFailure(AssertionError):
    pass


def expect(cond, msg):
    if not cond:
        raise GateFailure(msg)


def gate_layout_parsing(parse):
    valid = (
        '# Layout\n\nExplanatory text is ignored.\n\n'
        '## Homes\n\n- `maintenance/`\n* `reference/` takes `*.ref.md`, `api/**`\n  + `reports/`\n\n'
        '## Frozen paths\n\n- `docs/reports/`\n'
        '## Notes\n\n- a list line outside both sections is ignored\n'
    )
    empty = '## Homes\n\n## Frozen paths\n'
    cases = [
        ('no backticks', '## Homes\n- `maintenance/`\n- reference/\n## Frozen paths\n', 3),
        ('duplicate heading', '## Homes\n- `a/`\n## Frozen paths\n## Homes\n', 4),
        ('home twice', '## Homes\n- `a/`\n- `b/`\n- `a/` takes `*.md`\n## Frozen paths\n', 4),
        ('frozen without backticks', '## Homes\n## Frozen paths\n- docs/reports/\n', 3),
        ('missing heading', '## Homes\n- `a/`\n', 2),
    ]
    with tempfile.TemporaryDirectory() as tmp:
        def write(name, text):
            p = os.path.join(tmp, name)
            with open(p, 'w', encoding='utf-8') as f:
                f.write(text)
            return p

        got = parse(write('valid.md', valid))
        expect(got.homes == {'maintenance/': (), 'reference/': ('*.ref.md', 'api/**'), 'reports/': ()},
               'valid homes parsed as %r' % (got.homes,))
        expect(list(got.homes) == ['maintenance/', 'reference/', 'reports/'], 'homes out of file order')
        expect(got.frozen == ['docs/reports/'], 'valid frozen parsed as %r' % (got.frozen,))
        got = parse(write('empty.md', empty))
        expect(got.homes == {} and got.frozen == [], 'empty sections parsed as %r' % (got,))
        for i, (label, text, line) in enumerate(cases):
            path = write('bad%d.md' % i, text)
            try:
                parse(path)
            except LayoutError as e:
                expect(e.line == line, '%s: error at line %s, expected %d' % (label, e.line, line))
                expect(e.path == path, '%s: error names %r, expected %r' % (label, e.path, path))
                if label == 'frozen without backticks':  # T-0577: the refusal names the expected form
                    expect('one backticked glob per line' in e.reason, '%s: reason %r' % (label, e.reason))
                continue
            raise GateFailure('%s: parsed without an error' % label)


KIND_HEADER = '| ' + ' | '.join(KIND_COLUMNS) + ' |\n| ' + ' | '.join(['---'] * len(KIND_COLUMNS)) + ' |\n'


def _kind_row(rid, kind='specs', **over):
    cells = {'id': '`%s`' % rid, 'kind': kind, 'holds': 'the system', 'not': 'plans -> `planning/`', 'why': 'one place',
             'writer': '-', 'form': 'kebab', 'life': '-', 'entry': '-', 'read': 'when using it', 'owner': '-'}
    cells.update(over)
    return '| ' + ' | '.join(cells[c] for c in KIND_COLUMNS) + ' |\n'


def gate_layout_sections(parse):
    base = '## Homes\n- `specs/`\n- `reports/`\n## Frozen paths\n'
    kinds = '## Kinds\n' + KIND_HEADER + _kind_row('specs/') + _kind_row('reports/', 'reports')
    decide = ('## Decide\n1. Is it evidence of something that happened? yes -> `reports/`\n'
              '2. Is it a description of the system? yes -> `specs/`\notherwise -> `specs/`\n')
    legacy = '## Legacy\n- `reports/old/**`\n- `imported/**`\n'
    levels = '## Levels\n- `D-12` error\n## Grandfathered\n- `specs/old.md`\n## Caps\n- `D-14` 20\n'
    contracts = '## Folder contracts\n- CONTEXT.md\n- `CONTEXT.md`\n'
    old_style = '## Homes\n- `maintenance/`\n## Frozen paths\n- `x/`\n## Kinds is mentioned in prose only\n'
    cases = [
        ('unknown kind', base + '## Kinds\n' + KIND_HEADER + _kind_row('specs/', 'diary'), 8),
        ('row for a home that is not listed', base + '## Kinds\n' + KIND_HEADER + _kind_row('guides/', 'guides'), 8),
        ('prose line under Kinds', base + '## Kinds\nsome prose\n', 6),
        ('header missing a column', base + '## Kinds\n| id | kind |\n| --- | --- |\n', 6),
        ('duplicate row id', base + '## Kinds\n' + KIND_HEADER + _kind_row('specs/') + _kind_row('specs/'), 9),
        ('missing required value', base + '## Kinds\n' + KIND_HEADER + _kind_row('specs/', holds='-'), 8),
        ('Kinds heading twice', base + kinds + '## Kinds\n', 10),
        ('Decide line outside the form', base + '## Decide\n1. Is it a plan? maybe\n', 6),
        ('Decide numbering skips', base + '## Decide\n2. Is it a plan? yes -> `specs/`\n', 6),
        ('Decide with no otherwise', base + '## Decide\n1. Is it a plan? yes -> `specs/`\n', 6),
        ('Decide line after otherwise', base + '## Decide\notherwise -> `specs/`\n1. Is it a plan? yes -> `specs/`\n', 7),
        ('Legacy line without backticks', base + '## Legacy\n- reports/old/**\n', 6),
        ('Levels line with an unknown level', base + '## Levels\n- `D-12` fatal\n', 6),
        ('Grandfathered line without backticks', base + '## Grandfathered\n- specs/old.md\n', 6),
        ('Caps line without a number', base + '## Caps\n- `D-14` many\n', 6),
        ('Folder contracts line naming another file', base + '## Folder contracts\n- AGENTS.md\n', 6),
    ]
    with tempfile.TemporaryDirectory() as tmp:
        def write(name, text):
            p = os.path.join(tmp, name)
            with open(p, 'w', encoding='utf-8') as f:
                f.write(text)
            return p

        got = parse(write('ok.md', base + kinds + '\n' + decide + '\n' + legacy + levels + contracts))
        expect(got.contracts == (CONTRACT,) and declared(got), 'folder contracts parsed as %r' % (got.contracts,))
        expect(list(got.kinds) == ['specs/', 'reports/'], 'kinds parsed as %r' % (list(got.kinds),))
        expect(got.kinds['reports/']['kind'] == 'reports' and got.kinds['specs/']['read'] == 'when using it',
               'kind row fields parsed wrong: %r' % (got.kinds,))
        expect(got.decide == (('Is it evidence of something that happened?', 'reports/'),
                              ('Is it a description of the system?', 'specs/'), ('otherwise', 'specs/')),
               'decide parsed as %r' % (got.decide,))
        expect(got.legacy == ['reports/old/**', 'imported/**'], 'legacy parsed as %r' % (got.legacy,))
        expect(got.levels == {'D-12': 'error'} and got.grandfathered == ['specs/old.md'],
               'levels or grandfathered parsed as %r' % (got,))
        expect(got.caps == {'D-14': 20}, 'caps parsed as %r' % (got,))
        expect(got.homes == {'specs/': (), 'reports/': ()} and got.frozen == [], 'homes or frozen changed: %r' % (got,))
        got = parse(write('old.md', old_style))
        expect(got.kinds == {} and got.decide == () and got.legacy == [] and got.frozen == ['x/']
               and got.contracts == () and not declared(got),
               'an older-style file parsed as %r' % (got,))
        for i, (label, text, line) in enumerate(cases):
            path = write('bad%d.md' % i, text)
            try:
                parse(path)
            except LayoutError as e:
                expect(e.line == line, '%s: error at line %s, expected %d' % (label, e.line, line))
                expect(e.path == path, '%s: error names %r, expected %r' % (label, e.path, path))
                continue
            raise GateFailure('%s: parsed without an error' % label)


def gate_layout_other_tree(parse):
    """A .sdlc layout: free-text kinds, no Homes or Frozen sections required."""
    text = '## Kinds\n' + KIND_HEADER + _kind_row('notes.md', 'notebook')
    with tempfile.TemporaryDirectory() as tmp:
        p = os.path.join(tmp, 'layout.md')
        with open(p, 'w', encoding='utf-8') as f:
            f.write(text)
        got = parse(p)
        expect(list(got.kinds) == ['notes.md'] and got.kinds['notes.md']['kind'] == 'notebook',
               'other-tree kinds parsed as %r' % (got.kinds,))
        with open(p, 'w', encoding='utf-8') as f:
            f.write('## Kinds\n| id | kind |\n')
        try:
            parse(p)
        except LayoutError:
            return
        raise GateFailure('other-tree layout with a short header parsed without an error')


def gate_import_detection(detect):
    yes = [
        '@AGENTS.md\n',
        '# Title\n\n@./AGENTS.md   \n',
        '```\n@AGENTS.md\n```\n@AGENTS.md\n',
        '~~~~\n```\n~~~~\n@./AGENTS.md\r\n',
    ]
    no = [
        '',
        '```\n@AGENTS.md\n```\n',
        '~~~ md\n@./AGENTS.md\n~~~\n',
        '````\n```\n@AGENTS.md\n````\n',
        '```\n@AGENTS.md\n',
        '  @AGENTS.md\n',
        '@AGENTS.md.bak\n',
        'See @AGENTS.md\n',
    ]
    for text in yes:
        expect(detect(text) is True, 'missed the import in %r' % text)
    for text in no:
        expect(detect(text) is False, 'counted an import in %r' % text)


def gate_digest(digest_of):
    # Expected values: printf 'line one\nline two\n' | shasum -a 256 (first 12 hex characters).
    lf = 'line one\nline two\n'
    crlf = 'line one\r\nline two\r\n'
    want = 'e9024f1a07d2'
    got = digest_of(lf)
    expect(got == want, 'LF text hashed to %r, expected %r' % (got, want))
    got = digest_of(crlf)
    expect(got == want, 'CRLF text hashed to %r, expected %r' % (got, want))


def _digest_raw(text):
    """Defect variant: hashes without normalizing line endings."""
    return hashlib.sha256(text.encode('utf-8', 'surrogateescape')).hexdigest()[:12]


def _digest_prefix(length):
    """Defect variant: returns a prefix of a different length."""
    return lambda text: hashlib.sha256(text.replace('\r\n', '\n').encode('utf-8')).hexdigest()[:length]


# Fixtures for the setup and check gates: throwaway Git work trees named `demo`.

ROOT_STARTER = '# demo\n\n## What this repository is\n\n## Shared rules\n\n## Checks\n\n'
ROLE_LINE = "Do not spawn another plugin's builder, planner, or reviewer agent in their place."
STUB = '@AGENTS.md\n'
BASE_FILES = ['AGENTS.md', 'CLAUDE.md', 'docs/AGENTS.md', 'docs/CLAUDE.md', 'docs/layout.md']  # the v1 set
CONTRACT_BASE_FILES = ['AGENTS.md', 'CLAUDE.md', 'docs/CONTEXT.md', 'docs/layout.md']  # the v2 set, a declared repo
V1_LAYOUT = {'docs/layout.md': LAYOUT_V1}  # seeds an undeclared repo
V2_LAYOUT = {LAYOUT_PATH: _rename_work_home(CONTRACT_LAYOUT_TEMPLATE, 'docs/tickets/')}  # seeds a v2 repo, as a v2 init wrote
TYPED_BASE_FILES = ['AGENTS.md', 'CLAUDE.md', 'docs/CONTEXT.md', 'docs/CONTRIBUTING.md', 'docs/INDEX.md',
                    'docs/layout.md']  # the typed set (T-0996)
TYPED_SDLC_FILES = ['docs/tickets/CONTEXT.md', 'docs/tickets/by-hand.md']  # what a typed init of a new project adds for its tickets (T-1338)
OLD_SDLC_FILES = ['.sdlc/CONTEXT.md', '.sdlc/INSTRUCTIONS.md', '.sdlc/by-hand.md', '.sdlc/messages/.gitignore',
                    '.sdlc/messages/CONTEXT.md', '.sdlc/messages/done/CONTEXT.md', '.sdlc/messages/messages-run.py',
                    '.sdlc/messages/new/CONTEXT.md', '.sdlc/messages/read/CONTEXT.md',
                    'docs/tickets/CONTEXT.md']  # the same with the settings in .sdlc/config (T-0996 step 3)
RICH_DOCS = {
    'docs/alpha/design.md': '# Design\n',
    'docs/alpha/notes/one.md': '# One\n',
    'docs/alpha/README.md': '# Alpha\n',
    'docs/README.md': '# Docs\n',
    'docs/beta/only.md': '# Only\n',
    'docs/loose.md': '# Loose\n',
    'docs/guides/README.md': '# Operating\n',
    'docs/reports/2026-09-29.md': '# Report\n',
}
RICH_CONTENTS = ('- [README.md](README.md)\n- [alpha/](alpha/AGENTS.md)\n- [beta/only.md](beta/only.md)\n'
                 '- [guides/](guides/README.md)\n- `reports/`\n- [loose.md](loose.md)\n')
RICH_CONTRACT_CONTENTS = RICH_CONTENTS.replace('alpha/AGENTS.md', 'alpha/' + CONTRACT)


def _git(root, *args):
    subprocess.run(('git', '-C', root) + args, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _put(root, path, content):
    full = os.path.join(root, *path.split('/'))
    if not os.path.isdir(os.path.dirname(full)):
        os.makedirs(os.path.dirname(full))
    with open(full, 'wb') as f:
        f.write(content if isinstance(content, bytes) else content.encode('utf-8'))


@contextlib.contextmanager
def _fixture(files=None, track=()):
    """A fresh `git init` work tree holding files; paths in track are added to the index."""
    tmp = tempfile.mkdtemp(prefix='onboard-selftest-')
    root = os.path.join(tmp, 'demo')
    try:
        os.mkdir(root)
        _git(root, 'init', '-q')
        for path, content in (files or {}).items():
            _put(root, path, content)
        if track:
            _git(root, 'add', '-f', '--', *track)
        yield root
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _snapshot(root):
    snap = {}
    for folder, dirs, names in os.walk(root):
        rel = os.path.relpath(folder, root).replace(os.sep, '/')
        if rel == '.':
            dirs[:] = [d for d in dirs if d != '.git']
        snap[rel + '/'] = None
        for name in names:
            with open(os.path.join(folder, name), 'rb') as f:
                snap[(name if rel == '.' else rel + '/' + name)] = f.read()
    return snap


def _files(root):
    return sorted(k for k, v in _snapshot(root).items() if v is not None)


def _text(root, path):
    return _read(os.path.join(root, *path.split('/')))


def _call(fn, root, impl, **kw):
    out, err = io.StringIO(), io.StringIO()
    rc = fn(root, impl, out=out, err=err, **kw)
    return rc, out.getvalue(), err.getvalue()


def _region(version, text, digest_of=None):
    """A managed region written by hand: markers around text, hashed from digest_of (default text)."""
    return START_MARKER % (version, digest(text if digest_of is None else digest_of)) + '\n' + text + END_MARKER + '\n'


def _parts(text, what):
    """(bytes before the start marker line, Block, bytes after the end marker line), by the real parser."""
    found = _find_block(text)
    expect(found.status == 'block', '%s: expected one well-formed block, found %s %s'
           % (what, found.status, found.reason or ''))
    lines = _split_keep(text)
    return ''.join(lines[:found.block.start]), found.block, ''.join(lines[found.block.end + 1:])


FIRST_SETTINGS = '\n<!-- sdlc:settings:start -->\n## SDLC settings\n\nwork_root: docs/tickets\n<!-- sdlc:settings:end -->\n'


def _without_settings(text):
    """text without the settings block that setup --init added after it."""
    for block in (FIRST_SETTINGS, FIRST_SETTINGS.replace('\n', '\r\n')):
        text = text.replace(block, '')
    return text


def _expect_hash(block, what, version=TEMPLATE_VERSION):
    expect(block.version == version, '%s: block is v%d, expected v%d' % (what, block.version, version))
    expect(block.digest == digest(block.text), '%s: marker hash %s does not match the block text' % (what, block.digest))


def gate_create(impl):
    """setup --init in a new repo declares typed folder files in the docs/layout.md it creates and writes the typed set
    (T-0996): the root pair (a TYPED_VERSION block, the v1 stub), docs/CONTEXT.md, docs/CONTRIBUTING.md
    and docs/INDEX.md, every docs block that version too, and the routes block after the root block; no stub under docs/, and no .sdlc/ and
    no path into it or into the plugin (T-1338)."""
    _gate_create(impl, {}, True)


def gate_create_v2(impl):
    """In a repo whose docs/layout.md declares folder contracts only (V2_LAYOUT), setup --init writes the v2 set: the
    root pair (a v2 block linking docs/CONTEXT.md, the v1 stub) and docs/CONTEXT.md, with no stub under docs/ and no
    routes block."""
    _gate_create(impl, V2_LAYOUT, False)


def _gate_create(impl, seed, typed):
    docs = 'docs/' + CONTRACT
    version = TYPED_VERSION if typed else CONTRACT_VERSION
    with _fixture(seed) as root:
        rc, out, err = _call(run_setup, root, impl, init=True, mode='factory')
        expect(rc == 0, 'empty fixture: setup exited %d: %s' % (rc, err.strip()))
        expect(_files(root) == sorted((TYPED_BASE_FILES + TYPED_SDLC_FILES if typed else CONTRACT_BASE_FILES)
                                      + [SETTINGS_PATH]),
               'empty fixture: files are %r' % _files(root))
        if typed:
            entry, root_text = _text(root, 'docs/tickets/CONTEXT.md'), _text(root, 'AGENTS.md')
            expect('`sdlc:ticket` skill' in entry and '](by-hand.md)' in entry and '.sdlc' not in entry, 'docs/tickets/CONTEXT.md: %r' % entry)
            expect('through the `sdlc:ticket` skill' in root_text and '.sdlc' not in root_text and 'scripts/' not in root_text
                   and "plugin's `" not in root_text, 'AGENTS.md names a path into .sdlc/ or the plugin: %r' % root_text)
            expect('- [tickets/](tickets/CONTEXT.md)\n' in _text(root, 'docs/INDEX.md'),  # T-1061: D-19's route
                   'docs/INDEX.md does not link the work root setup wrote: %r' % _text(root, 'docs/INDEX.md'))
        before, block, after = _parts(_text(root, 'AGENTS.md'), 'AGENTS.md')
        expect(before == ROOT_STARTER, 'AGENTS.md: starter text is %r' % before)
        routes = '\n' + render_routes(root) if typed else ''
        expect(_without_settings(after) == routes, 'AGENTS.md: text after the block: %r' % after)
        if typed:
            expect('](docs/INDEX.md) to find a file' in after and '](docs/CONTRIBUTING.md) before adding' in after
                   and _routes_for(root, []).label == 'current', 'AGENTS.md: the routes block is %r' % after)
        _expect_hash(block, 'AGENTS.md', version)
        for line in (ROOT_CONTRACT_LINE, 'Managed by SDLC onboard, template %d.' % version, ROLE_LINE) + ((PRECEDENCE_SENTENCE,) if typed else ()):
            expect(line in block.text, 'AGENTS.md: block lacks %r' % line)
        expect(typed or 'The `.sdlc/CONTEXT.md` Folder layout' in block.text, 'AGENTS.md: the block does not name .sdlc/CONTEXT.md')
        expect(_text(root, 'CLAUDE.md') == _region(TEMPLATE_VERSION, STUB), 'CLAUDE.md is %r' % _text(root, 'CLAUDE.md'))
        before, block, after = _parts(_text(root, docs), docs)
        expect(before == '' and after == '', '%s: starter text %r %r' % (docs, before, after))
        _expect_hash(block, docs, version)
        expect(block.text.startswith('# Documents\n\nPick one home from the table, then read one file.'),
               '%s: block starts %r' % (docs, block.text[:60]))
        if typed:
            expect('## Adding a document' not in block.text and '## Contents' not in block.text,
                   '%s: the typed block keeps Adding a document or Contents' % docs)
            for path, head in (('docs/CONTRIBUTING.md', '# Adding a document\n'), ('docs/INDEX.md', '## Contents\n')):
                before, more, after = _parts(_text(root, path), path)
                _expect_hash(more, path, version)
                expect(before == '' and after == '' and more.text.startswith(head), '%s: %r' % (path, more.text[:60]))
            contributing = _parts(_text(root, 'docs/CONTRIBUTING.md'), 'docs/CONTRIBUTING.md')[1].text
            expect(TYPED_STEP3 in contributing and CONTRACT_STEP3 not in contributing,
                   'docs/CONTRIBUTING.md: step 3 does not say INDEX.md is generated')
            expect(_parts(_text(root, 'docs/INDEX.md'), 'docs/INDEX.md')[1].text == '## Contents\n\n- [tickets/](tickets/CONTEXT.md)\n',
                   'docs/INDEX.md: contents in an empty fixture (the work root setup wrote)')
        else:
            expect(CONTRACT_STEP3 in block.text and DOCS_STEP3 not in block.text, '%s: step 3 does not name CONTEXT.md' % docs)
        # T-0857: a new repo keeps its tickets in docs/tickets/, so the templates name the work home tickets/
        homes = ['tickets' if h == 'work' else h for h in DOC_KINDS]
        for home in homes:
            expect('| `%s/` |' % home in block.text, '%s: the table lacks the home %s/' % (docs, home))
        expect('| `tickets/` | Ticket and task folders, the generated `ROADMAP.md` and `NOTES.md` | '
               'Designs and plans under review -> `planning/` |' in block.text, '%s: the tickets/ row is wrong' % docs)
        expect('otherwise' not in block.text and '13. None of the above, or unsure: `other/`.' in block.text,
               '%s: the decision list is missing or malformed' % docs)
        expect(re.search(r'^1\. .*: `tickets/`\.$', block.text, re.M), '%s: tickets/ is not first in Which home' % docs)
        expect(typed or block.text.endswith('## Contents\n\n'), '%s: contents in an empty fixture: %r'
               % (docs, block.text[-80:]))
        expect(_text(root, LAYOUT_PATH) == _rename_work_home(LAYOUT_TEMPLATE if typed else CONTRACT_LAYOUT_TEMPLATE,
                                                             'docs/tickets/'),
               'docs/layout.md is not the default layout with the tickets/ home')
        layout = parse_layout(os.path.join(root, 'docs', 'layout.md'))
        expect(list(layout.homes) == [h + '/' for h in homes] and layout.frozen == ['docs/reports/'],
               'default layout parsed as %r' % (layout,))
        expect(declared(layout) and layout.typed == typed,
               'the layout setup --init created does not declare folder contracts (typed %s): %r' % (typed, layout))
        expect(list(layout.kinds) == [h + '/' for h in homes] and layout.decide[-1] == ('otherwise', 'other/'),
               'default layout kinds or decide parsed as %r' % (layout,))
        work = layout.kinds.get('tickets/', {})
        expect((work.get('kind'), work.get('form'), work.get('life'), work.get('owner'))
               == ('work', '`NNNN-slug/handoff.md`, `ROADMAP.md`, `NOTES.md`', 'close dot-renames in place', '`tickets.py`'),
               'default layout tickets/ Kinds row is %r' % (work,))
        expect(layout.decide[0][1] == 'tickets/', 'default layout Decide does not start with tickets/: %r' % (layout.decide,))
    untracked = dict(RICH_DOCS, **{'docs/alpha/draft.md': '# Not tracked\n'})
    with _fixture(dict(untracked, **seed), track=sorted(RICH_DOCS)) as root:
        rc, out, err = _call(run_setup, root, impl, init=True, mode='factory')
        expect(rc == 0, 'topic fixture: setup exited %d: %s' % (rc, err.strip()))
        base = TYPED_BASE_FILES + TYPED_SDLC_FILES + ['docs/alpha/' + CONTRACT, 'docs/alpha/INDEX.md'] if typed else (
            CONTRACT_BASE_FILES + ['docs/alpha/' + CONTRACT])
        want = sorted(base + list(untracked) + [SETTINGS_PATH])
        expect(_files(root) == want, 'topic fixture: files are %r' % _files(root))
        expect('docs/reference/' not in _snapshot(root), 'topic fixture: created an empty folder docs/reference/')
        working = _split_template(WORKING_CONTEXT_TEMPLATE).before.replace('<folder name>', 'alpha')
        contents = ('## Contents\n\n- [README.md](README.md)\n- [design.md](design.md)\n- [notes/one.md](notes/one.md)\n')
        if typed:
            text = _text(root, 'docs/alpha/' + CONTRACT)
            expect(text == working.rstrip('\n') + '\n' and find_block(text).status == 'none',
                   'typed topic CONTEXT.md is %r' % text)
            before, block, after = _parts(_text(root, 'docs/alpha/INDEX.md'), 'docs/alpha/INDEX.md')
            _expect_hash(block, 'docs/alpha/INDEX.md', version)
            expect(before == '' and after == '' and block.text == contents, 'typed topic INDEX.md is %r' % block.text)
            _, block, _ = _parts(_text(root, 'docs/INDEX.md'), 'docs/INDEX.md')
            expect(block.text == '## Contents\n\n' + RICH_CONTENTS.replace('alpha/AGENTS.md', 'alpha/INDEX.md')
                   .replace('- [beta/only.md](beta/only.md)\n', '- [beta/only.md](beta/only.md)\n- [tickets/](tickets/CONTEXT.md)\n'),
                   'docs/INDEX.md contents: %r' % block.text)
            expect('docs/alpha/' not in _text(root, 'AGENTS.md'),  # T-1061: docs/INDEX.md routes to the nested folder
                   'the routes block declares the nested docs/alpha/')
        else:
            before, block, after = _parts(_text(root, 'docs/alpha/' + CONTRACT), 'docs/alpha/' + CONTRACT)
            expect(before == working, 'topic contract starter is %r' % before)
            expect(before.startswith('# alpha\n\nOne job: ') and '\n## Reads\n' in before and '\n## Writes\n' in before
                   and '\n## Check\n' in before, 'topic contract is not the working shape: %r' % before)
            expect(block.text == contents and after == '', 'topic contract block is %r' % block.text)
            _, block, _ = _parts(_text(root, docs), docs)
            expect(block.text.endswith('## Contents\n\n' + RICH_CONTRACT_CONTENTS), '%s contents: %r'
                   % (docs, block.text[block.text.find('## Contents'):]))
    if not typed:
        return
    with _fixture({'docs': 'a regular file named docs\n', 'README.md': '# demo\n'}) as root:
        snap = _snapshot(root)
        rc, out, err = _call(run_setup, root, impl, init=True)
        expect(rc != 0, 'docs is a regular file: setup exited 0')
        expect(_snapshot(root) == snap, 'docs is a regular file: the fixture changed')
        expect('docs' in err, 'docs is a regular file: stderr does not name docs: %r' % err)


def _render_routes_unfiltered(root, planned=()):
    """Defect variant: the routes block over every typed file, .sdlc/runtime/, the mailbox and ticket folders too."""
    global route_sources
    real = route_sources
    route_sources = lambda paths: sorted(p for p in set(paths) if p.rsplit('/', 1)[-1] in dict(ROUTE_USES))  # noqa: E731
    try:
        return render_routes(root, planned)
    finally:
        route_sources = real


def _render_routes_nested(root, planned=()):
    """Defect variant: the v1 routes block, one line per typed folder, nested ones too (T-1061)."""
    global route_top
    real = route_top
    route_top = lambda files: files  # noqa: E731
    try:
        return render_routes(root, planned)
    finally:
        route_top = real


def gate_routes(impl):
    """The routes block (T-0996): setup --init in a typed repo creates it after the root block, declaring the typed
    files it writes; --dry-run shows it and writes nothing; a second run is a no-op; a new typed file makes it stale
    and setup without --init refreshes it; refresh_routes creates, replaces and returns False when current; the
    per-checkout folders, .sdlc/runtime/, ticket folders and nested docs/ folders (T-1061) are left out, and
    docs/INDEX.md links a home's CONTEXT.md even beside a README.md; a v2 repo gets no block and check labels it."""
    sdlc_line = '- `.sdlc/`: [CONTEXT.md](.sdlc/CONTEXT.md) first; [INSTRUCTIONS.md](.sdlc/INSTRUCTIONS.md) before working there'
    mailbox_line = '- `.sdlc/messages/`: [CONTEXT.md](.sdlc/messages/CONTEXT.md) first'
    for settings in (True, False):  # T-1338: settings in the block, there or about to be written, that set a work_root route nothing of .sdlc/
        with _fixture({'AGENTS.md': MINE} if settings else {}) as root:
            rc, out, err = _call(run_setup, root, impl, dry_run=True, init=True)
            expect('+' + ROUTES_HEADING in out.splitlines() and '.sdlc/' not in out, 'dry run of a new project (settings %s): %r' % (settings, out))
            rc, out, err = _call(run_setup, root, impl, init=True)
            _put(root, '.sdlc/messages/CONTEXT.md', '# x\n')
            _put(root, '.sdlc/.gitignore', '*\n')
            expect('](docs/CONTEXT.md) first' in render_routes(root) and '.sdlc' not in render_routes(root) and _call(run_check, root, impl)[0] == 0,
                   'a new project routes its mailbox (settings %s): %r' % (settings, render_routes(root)))
    for files in ({'AGENTS.md': FIRST_SETTINGS.replace('work_root: docs/tickets', 'claim_days: 3')}, {SDLC_CONFIG_PATH: 'work_root: docs/mine\n'}):
        with _fixture(files) as root:
            expect(mailbox_line in render_routes(root), 'an old project does not route its mailbox: %r' % files)
    with _fixture({SDLC_CONFIG_PATH: 'work_root: docs/tickets\n'}) as root:
        rc, out, err = _call(run_setup, root, impl, dry_run=True, init=True)
        lines = out.splitlines()
        expect(rc == 0 and '+' + ROUTES_HEADING in lines and '+- `docs/`: [CONTEXT.md](docs/CONTEXT.md) first; '
               '[INDEX.md](docs/INDEX.md) to find a file; [CONTRIBUTING.md](docs/CONTRIBUTING.md) before adding or '
               'changing a file there' in lines and '+' + sdlc_line in lines and '+' + mailbox_line in lines,
               'dry run: the diff lacks the routes block: %r' % out)
        expect(all('+++ b/' + p in lines for p in OLD_SDLC_FILES), 'dry run: the planned .sdlc/ creates are missing')
        expect(_files(root) == [SDLC_CONFIG_PATH], 'dry run: wrote %r' % _files(root))
        rc, out, err = _call(run_setup, root, impl, init=True)
        text = _text(root, ROUTES_PATH)
        expect(rc == 0 and text.endswith(render_routes(root)) and text.count(ROUTES_HEADING) == 1
               and sdlc_line + '\n' in text and mailbox_line + '\n' in text,
               'init: the routes block is missing or not last: %r' % text[-400:])
        expect(all('created ' + p in out.splitlines() for p in OLD_SDLC_FILES), 'init: setup printed %r' % out)
        shutil.move(os.path.join(root, '.sdlc', 'messages'), os.path.join(root, 'mailbox-away'))
        expect(render_routes(root) == text[text.find(ROUTES_START_PREFIX):], 'a lane with no mailbox renders another block')
        shutil.move(os.path.join(root, 'mailbox-away'), os.path.join(root, '.sdlc', 'messages'))
        for path in ('.sdlc/runtime/tasks/x/CONTEXT.md', '.sdlc/messages/new/INDEX.md', '.sdlc/supervisor/CONTEXT.md',
                     'docs/tickets/0001-x/CONTEXT.md', 'docs/tickets/.0002-y/INDEX.md'):
            _put(root, path, '# x\n')
        _put(root, 'docs/tickets/INSTRUCTIONS.md', '# rules\n')  # nested: docs/INDEX.md routes to it (T-1061)
        _put(root, 'docs/INSTRUCTIONS.md', '# rules\n')
        rc, out, err = _call(run_check, root, impl)
        expect(rc != 0 and 'stale AGENTS.md routes block' in out.splitlines(), 'new typed files: check printed %r' % out)
        rc, out, err = _call(run_setup, root, impl)
        text = _text(root, ROUTES_PATH)
        text = text[text.find(ROUTES_HEADING):]
        expect(rc == 0 and 'updated AGENTS.md' in out.splitlines() and sdlc_line + '\n' in text
               and '[INSTRUCTIONS.md](docs/INSTRUCTIONS.md) before working there; ' in text
               and not any(word in text for word in ('runtime', 'messages/new', 'supervisor', '0001-x', '0002-y',
                                                     'docs/tickets/')),
               'refresh without --init: %r %r' % (out, text))
        rc, out, err = _call(run_check, root, impl)
        expect(rc == 0 and 'current AGENTS.md routes block' in out.splitlines(), 'after refresh: check printed %r' % out)
        snap = _snapshot(root)
        expect(not refresh_routes(root) and _snapshot(root) == snap, 'refresh_routes wrote a current block')
        os.remove(os.path.join(root, '.sdlc', 'INSTRUCTIONS.md'))
        expect(refresh_routes(root) and '(.sdlc/INSTRUCTIONS.md)' not in _text(root, ROUTES_PATH),
               'refresh_routes kept a gone file')
        _put(root, ROUTES_PATH, ROOT_STARTER)
        rc, out, err = _call(run_setup, root, impl)
        expect(rc == 0 and '--init would add the routes block to AGENTS.md' in err.splitlines()
               and _text(root, ROUTES_PATH) == ROOT_STARTER, 'no --init, block missing: %d %r %r' % (rc, out, err))
        expect(route_sources(['docs/reports/2026-10-05-run/CONTEXT.md', 'docs/tickets/0001-x/CONTEXT.md'])
               == ['docs/reports/2026-10-05-run/CONTEXT.md'], 'a dated report folder was read as a ticket folder')
        expect(refresh_routes(root) and _text(root, ROUTES_PATH) == ROOT_STARTER + '\n' + render_routes(root),
               'refresh_routes did not append the block: %r' % _text(root, ROUTES_PATH))
        _put(root, 'docs/tickets/README.md', '# Tickets\n')
        rc, out, err = _call(run_setup, root, impl)
        expect(rc == 0 and '- [tickets/](tickets/CONTEXT.md)\n' in _text(root, 'docs/INDEX.md'),
               'a home with a README.md: docs/INDEX.md is %r' % _text(root, 'docs/INDEX.md'))
    with _fixture(V2_LAYOUT) as root:
        _call(run_setup, root, impl, init=True)
        snap = _snapshot(root)
        expect(ROUTES_START_PREFIX not in _text(root, ROUTES_PATH) and not refresh_routes(root) and _snapshot(root) == snap,
               'a v2 repo got a routes block')
        rc, out, err = _call(run_check, root, impl)
        expect(rc == 0 and 'routes block' not in out, 'a v2 repo: check printed %r' % out)
    _gate_routes_edited(impl)


def _gate_routes_edited(impl):
    """#514 (T-1192): a routes block edited by hand is reported and kept byte for byte by check, the preview, remove,
    setup, setup --yes and refresh_routes, with and without a new route input; only --force replaces it. An untouched
    block still refreshes when docs/INSTRUCTIONS.md appears."""
    manual = '- manual task route\n'
    with _fixture() as root:
        _call(run_setup, root, impl, init=True)
        clean = _text(root, ROUTES_PATH)
        edited = clean.replace(ROUTES_HEADING + '\n', ROUTES_HEADING + '\n' + manual)
        expect(edited != clean, 'the fixture edit changed nothing')
        _put(root, ROUTES_PATH, edited)
        for step in ('same inputs', 'a new typed file'):
            if step != 'same inputs':
                _put(root, 'docs/INSTRUCTIONS.md', '# rules\n')
            rc, out, err = _call(run_check, root, impl)
            expect(rc == 1 and 'edited AGENTS.md routes block' in out.splitlines()
                   and 'edited AGENTS.md routes block' in err, '%s: check gave %d %r %r' % (step, rc, out, err))
            out, err = io.StringIO(), io.StringIO()
            rc = run_remove(root, out=out, err=err)
            expect(rc == 1 and 'edited AGENTS.md: the routes block' in err.getvalue(), '%s: remove gave %d %r'
                   % (step, rc, err.getvalue()))
            rc, out, err = _call(run_setup, root, impl, dry_run=True)
            expect(rc == 0 and '-' + manual not in out and '--force' in err, '%s: the preview gave %d %r %r'
                   % (step, rc, out, err))
            rc, out, err = _call(run_setup, root, impl)
            expect(rc == 0 and 'edited AGENTS.md routes block' in err and _text(root, ROUTES_PATH) == edited,
                   '%s: setup changed the edited block: %d %r' % (step, rc, err))
            r = subprocess.run([sys.executable, '-B', os.path.abspath(__file__), 'setup', '--yes'], cwd=root,
                               stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               universal_newlines=True)
            expect(r.returncode == 0 and 'edited AGENTS.md routes block' in r.stderr
                   and _text(root, ROUTES_PATH) == edited, '%s: setup --yes changed the edited block: %d %r'
                   % (step, r.returncode, r.stderr))
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                wrote = refresh_routes(root)
            expect(not wrote and 'edited AGENTS.md routes block' in err.getvalue() and _text(root, ROUTES_PATH) == edited,
                   '%s: refresh_routes changed the edited block: %r' % (step, err.getvalue()))
        rc, out, err = _call(run_setup, root, impl, force=True)
        text = _text(root, ROUTES_PATH)
        expect(rc == 0 and manual not in text and text.endswith(render_routes(root)) and '(docs/INSTRUCTIONS.md)' in text,
               '--force did not restore the generated block: %d %r' % (rc, text[-400:]))
        for refresh in (lambda: _call(run_setup, root, impl), lambda: refresh_routes(root)):
            _put(root, ROUTES_PATH, clean)  # an untouched block, its input list one file behind
            refresh()
            expect(_text(root, ROUTES_PATH) == text, 'an untouched block did not refresh after docs/INSTRUCTIONS.md')
        _put(root, ROUTES_PATH, clean.replace('\n', '\r\n'))
        rc, out, err = _call(run_check, root, impl)
        expect('stale AGENTS.md routes block' in out.splitlines(), 'an untouched CRLF block: check printed %r' % out)


NESTED_DOCS = {
    'docs/guides/release.md': '# Release\n',
    'docs/guides/setup/one.md': '# One\n',
    'docs/guides/setup/two.md': '# Two\n',
    'docs/specs/api.md': '# API\n',
    'docs/reports/2026-10-05-a.md': '# A\n',
    'docs/reports/2026-10-05-b.md': '# B\n',
}


def _render_without_nested(model):
    return render_templates(model._replace(nested=()))


def _render_linking_frozen_entries(model):
    nested = {t.name + '/' for t in model.nested}
    return render_templates(model._replace(homes=[h._replace(entry=h.path in nested) for h in model.homes]))


def _render_nested_for_every_home(model):
    extra = [Topic(h.path.rstrip('/'), ['x.md'], False) for h in model.homes]
    return render_templates(model._replace(nested=list(model.nested) + extra))


def gate_nested_entries(impl):
    """A home, and a topic folder under a home, with two or more documents gets an entry: the v1 pair in an undeclared
    repo, a CONTEXT.md alone in a declared one. A frozen home gets none and is not linked."""
    for label, seed, name, stubs in (('undeclared', V1_LAYOUT, 'AGENTS.md', True), ('declared', V2_LAYOUT, CONTRACT, False),
                                     ('typed', {}, 'INDEX.md', False)):
        _gate_nested(impl, label, seed, name, stubs)


def _gate_nested(impl, label, seed, name, stubs):
    files = dict(NESTED_DOCS, **seed)
    with _fixture(files, track=sorted(NESTED_DOCS)) as root:
        rc, out, err = _call(run_setup, root, impl, init=True)
        expect(rc == 0, '%s nested fixture: setup exited %d: %s' % (label, rc, err.strip()))
        files = _files(root)
        for want in ('docs/guides/' + name, 'docs/guides/setup/' + name):
            expect(want in files, '%s nested fixture: %s was not created' % (label, want))
        for stub in ('docs/guides/CLAUDE.md', 'docs/guides/setup/CLAUDE.md'):
            expect((stub in files) == stubs, '%s nested fixture: %s %s' % (label, stub, 'missing' if stubs else 'written'))
        for gone in ('docs/specs/' + name, 'docs/reports/' + name):
            expect(gone not in files, '%s nested fixture: %s was created (one document, or a frozen home)' % (label, gone))
        _, block, _ = _parts(_text(root, 'docs/guides/' + name), 'docs/guides/' + name)
        expect('- [setup/](setup/%s)' % name in block.text and '- [release.md](release.md)' in block.text,
               '%s nested fixture: the home entry block is %r' % (label, block.text))
        _, block, _ = _parts(_text(root, 'docs/' + name), 'docs/' + name)
        expect('- [guides/](guides/%s)' % name in block.text, '%s nested fixture: docs/%s does not link the home entry'
               % (label, name))
        expect('reports/' + name not in block.text and '- `reports/`' in block.text,
               '%s nested fixture: docs/%s links the entry of the frozen reports/ home' % (label, name))
        rc, out, err = _call(run_check, root, impl)
        expect(rc == 0, '%s nested fixture: check after setup exited %d: %s %s' % (label, rc, out.strip(), err.strip()))


def _render_ignoring_contracts(model):
    """Defect variant: links every folder's AGENTS.md even where a CONTEXT.md is the entry."""
    return render_templates(model._replace(contracts=frozenset()))


def gate_context_contract(impl):
    """T-0918 dual-read in an undeclared repo: a docs/ folder holding a CONTEXT.md plans no AGENTS.md or CLAUDE.md,
    check labels it present, its parent links it, and nothing is written to it. Negative control: the same folder
    with neither file is missing."""
    contract = '# setup\n\nHand-written contract.\n\n- [one.md](one.md)\n'
    files = dict(NESTED_DOCS, **{'docs/guides/setup/CONTEXT.md': contract, 'docs/reports/CONTEXT.md': '# reports\n'},
                 **V1_LAYOUT)
    with _fixture(files, track=sorted(files)) as root:
        expect('docs/guides/setup/CONTEXT.md' not in list_documents(root), 'CONTEXT.md counted as a document')
        rc, out, err = _call(run_setup, root, impl, init=True)
        expect(rc == 0, 'contract fixture: setup exited %d: %s' % (rc, err.strip()))
        created = _files(root)
        for gone in ('docs/guides/setup/AGENTS.md', 'docs/guides/setup/CLAUDE.md'):
            expect(gone not in created, 'contract fixture: setup created %s beside a CONTEXT.md' % gone)
        expect(_text(root, 'docs/guides/setup/CONTEXT.md') == contract, 'contract fixture: setup wrote to CONTEXT.md')
        _, block, _ = _parts(_text(root, 'docs/guides/AGENTS.md'), 'docs/guides/AGENTS.md')
        expect('- [setup/](setup/CONTEXT.md)' in block.text, 'contract fixture: the home block is %r' % block.text)
        _, block, _ = _parts(_text(root, 'docs/AGENTS.md'), 'docs/AGENTS.md')
        expect('- [reports/](reports/CONTEXT.md)' in block.text,
               'contract fixture: docs/AGENTS.md does not link the frozen home\'s CONTEXT.md: %r' % block.text)
        rc, out, err = _call(run_check, root, impl)
        expect(rc == 0, 'contract fixture: check exited %d:\n%s%s' % (rc, out, err))
        expect('present docs/guides/setup/CONTEXT.md' in out.splitlines(), 'contract fixture: check printed %r' % out)
        expect('docs/guides/setup/AGENTS.md' not in out, 'contract fixture: check planned the pair: %r' % out)
        os.remove(os.path.join(root, 'docs', 'guides', 'setup', 'CONTEXT.md'))
        rc, out, err = _call(run_check, root, impl)
        lines = out.splitlines()
        expect(rc != 0 and all('missing docs/guides/setup/' + n in lines for n in ('AGENTS.md', 'CLAUDE.md')),
               'negative control: a folder with neither file checked %d:\n%s' % (rc, out))


# T-0920: the first 16 hex characters of the SHA-256 of each file v1.0.21's onboard.py `setup --init` wrote, run on
# 2026-12-02 from git tag v1.0.21 on these fixtures (docs/layout.md seeded with the bytes 1.0.21 itself created, so it
# is listed too). The v1 set is frozen: an undeclared repo renders these bytes, stamps included.
LEGACY_STUB = '2b2ec5c9cbfccc3f'
LEGACY_BYTES = {
    'empty': {'AGENTS.md': '1ca9328c5322cc0d', 'CLAUDE.md': LEGACY_STUB, 'docs/AGENTS.md': '3ec966305f513c6d',
              'docs/CLAUDE.md': LEGACY_STUB, 'docs/layout.md': 'eb49ec1269ea2471', '.sdlc/config': 'db1a0972c35c1596'},
    'rich': {'AGENTS.md': '6653830ddbbfe2ac', 'CLAUDE.md': LEGACY_STUB, 'docs/AGENTS.md': 'd467d2bc0ea88725',
             'docs/CLAUDE.md': LEGACY_STUB, 'docs/layout.md': 'b8cb682b604543fd', 'docs/alpha/AGENTS.md': '6cb9fba5e4083999',
             'docs/alpha/CLAUDE.md': LEGACY_STUB, 'docs/guides/AGENTS.md': '4423fb2300ccc460',
             'docs/guides/CLAUDE.md': LEGACY_STUB, 'docs/guides/setup/AGENTS.md': 'a24efc41b236d988',
             'docs/guides/setup/CLAUDE.md': LEGACY_STUB, '.sdlc/config': 'e3b0c44298fc1c14'},
}
LEGACY_DOCS = dict(RICH_DOCS, **NESTED_DOCS)


def _managed_bytes(root):
    """sha256 prefix per entry file, docs/layout.md and .sdlc/config in the fixture; the settings block setup added counts as
    the .sdlc/config with its lines, which 1.0.21 wrote (T-1337). The lane root in the root block is
    not frozen: it is what wtroot.root() says (T-0607), .wt/ since T-1254, so it is read back as 1.0.21 wrote it."""
    def old_root(p, v):
        now, then = b'`' + DEFAULT_LANES.encode() + b'`', b'`../<repo>.worktrees/`'
        if p != 'AGENTS.md' or now not in v:
            return v
        before, block, after = _parts(v.decode('utf-8'), p)
        return (before + _region(block.version, block.text.replace(now.decode(), then.decode())) + after).encode('utf-8')
    files = _snapshot(root)
    if FIRST_SETTINGS.encode() in files['AGENTS.md']:
        files.update({'AGENTS.md': files['AGENTS.md'].replace(FIRST_SETTINGS.encode(), b''), SDLC_CONFIG_PATH: b'work_root: docs/tickets\n'})
    return dict((p, hashlib.sha256(old_root(p, v)).hexdigest()[:16]) for p, v in files.items()
                if v is not None and (p.rsplit('/', 1)[-1] in ('AGENTS.md', 'CLAUDE.md', CONTRACT)
                                      or p in (LAYOUT_PATH, SDLC_CONFIG_PATH)))


def gate_legacy_bytes(impl):
    """An undeclared repo renders the 1.0.21 files byte for byte, stamps included (LEGACY_BYTES), and a v1 repo whose
    docs/layout.md is gone gets LAYOUT_V1 back, not the declaring layout, so its files stay the same bytes."""
    empty = {LAYOUT_PATH: _rename_work_home(LAYOUT_V1, 'docs/tickets/')}
    rich = dict(LEGACY_DOCS, **{LAYOUT_PATH: LAYOUT_V1, SDLC_CONFIG_PATH: ''})
    for label, files, track in (('empty', empty, ()), ('rich', rich, sorted(LEGACY_DOCS))):
        with _fixture(files, track) as root:
            rc, out, err = _call(run_setup, root, impl, init=True)
            expect(rc == 0, '%s v1 fixture: setup exited %d: %s' % (label, rc, err.strip()))
            got, want = _managed_bytes(root), LEGACY_BYTES[label]
            bad = sorted(p for p in set(got) | set(want) if got.get(p) != want.get(p))
            expect(not bad, '%s v1 fixture: not the 1.0.21 bytes: %s' % (label, ', '.join(bad)))
            if label != 'rich':
                continue
            os.remove(os.path.join(root, 'docs', 'layout.md'))
            rc, out, err = _call(run_check, root, impl)
            expect('current AGENTS.md' in out.splitlines() and 'missing ' + LAYOUT_PATH in out.splitlines(),
                   'v1 fixture with no layout: check printed %r' % out)
            rc, out, err = _call(run_setup, root, impl, init=True)
            got = _managed_bytes(root)
            bad = sorted(p for p in set(got) | set(want) if got.get(p) != want.get(p))
            expect(rc == 0 and not bad, 'v1 fixture with no layout: setup --init changed %s' % ', '.join(bad))


def gate_legacy_docs_contract(impl):
    """The v2 root block keys on the repo being declared and nothing else: a 1.0.21 tree (laid down by the real
    setup) that gains a hand-written docs/CONTEXT.md beside its kept docs/AGENTS.md keeps the 1.0.21 bytes, root
    block included, check reports it current, and setup and setup --init change nothing."""
    files = dict(LEGACY_DOCS, **{LAYOUT_PATH: LAYOUT_V1, SDLC_CONFIG_PATH: ''})
    top = '# Documents\n\nHand-written docs contract.\n'
    want = LEGACY_BYTES['rich']
    with _fixture(files, sorted(LEGACY_DOCS)) as root:
        rc, out, err = _call(run_setup, root, REAL, init=True)
        expect(rc == 0 and _managed_bytes(root) == want, 'undeclared fixture: setup --init did not write the 1.0.21 files')
        _put(root, 'docs/CONTEXT.md', top)
        _git(root, 'add', '-f', '--', 'docs/CONTEXT.md')
        rc, out, err = _call(run_check, root, impl)
        lines = out.splitlines()
        expect(rc == 0 and 'current AGENTS.md' in lines and 'present docs/CONTEXT.md' in lines,
               'undeclared fixture with docs/CONTEXT.md: check exited %d:\n%s%s' % (rc, out, err))
        for init in (False, True):
            rc, out, err = _call(run_setup, root, impl, init=init)
            got = dict((p, h) for p, h in _managed_bytes(root).items() if p != 'docs/' + CONTRACT)
            bad = sorted(p for p in set(got) | set(want) if got.get(p) != want.get(p))
            expect(rc == 0 and not bad and _text(root, 'docs/' + CONTRACT) == top,
                   'undeclared fixture with docs/CONTEXT.md: setup%s exited %d and changed %s'
                   % (' --init' if init else '', rc, ', '.join(bad) or 'docs/CONTEXT.md'))


def _render_v2_root_undeclared(model):
    """Defect variant: an undeclared repo's root block links docs/CONTEXT.md, stamped v2 (the rule T-0920 withdrew:
    a root block keyed on docs/CONTEXT.md existing). The rest of the set stays v1."""
    out = render_templates(model)
    out['AGENTS.md'] = render_templates(model._replace(declared=True))['AGENTS.md']
    return out


def _render_stub_beside_contracts(model):
    """Defect variant: a CLAUDE.md stub beside each CONTEXT.md."""
    out = render_templates(model)
    stub = _split_template(CLAUDE_TEMPLATE)
    for path in [p for p in out if p.endswith('/' + CONTRACT)]:
        out[path[:-len(CONTRACT)] + 'CLAUDE.md'] = stub
    return out


def _render_working_everywhere(model):
    """Defect variant: a hub folder gets the working shape."""
    out = render_templates(model)
    working = _split_template(WORKING_CONTEXT_TEMPLATE).before
    for path, t in list(out.items()):
        if HUB_STARTER in t.before:
            out[path] = t._replace(before=working.replace('<folder name>', path.rsplit('/', 2)[-2]))
    return out


def _render_agents_links(model):
    """Defect variant: a declared repo links every folder entry as AGENTS.md."""
    names = frozenset(t.name for t in list(model.nested) + list(model.topics))
    return render_templates(model._replace(kept=model.kept | names))


def _render_home_readme_links(model):
    """Defect variant: a declared repo's docs/CONTEXT.md links a home's README.md in place of its CONTEXT.md."""
    out = render_templates(model)
    if not model.declared:
        return out
    t = out['docs/' + CONTRACT]
    text = t.block
    for home in model.homes:
        if home.readme and home.entry:
            text = text.replace(_link(home.path, _entry(model, home.path.rstrip('/'))),
                                _link(home.path, home.path + 'README.md'))
    out['docs/' + CONTRACT] = t._replace(block=text)
    return out


def gate_folder_contracts(impl):
    """A declared repo renders both CONTEXT.md shapes and no stub: docs/CONTEXT.md (the docs block, v2), a hub
    CONTEXT.md for a folder that links a child contract, a working one (Reads, Writes, Check) for the rest, each
    with its block last and no @ import; the root block (v2) links docs/CONTEXT.md and the root stub stays v1. A
    frozen home's existing v1 pair is kept and linked as it is, and a home with a README.md is linked by its own
    CONTEXT.md, not the README. check is clean and docs_check raises nothing on a
    CONTEXT.md."""
    kept = {'docs/reports/AGENTS.md': '# reports\n\n- [2026-09-29.md](2026-09-29.md)\n', 'docs/reports/CLAUDE.md': STUB}
    files = dict(LEGACY_DOCS, **kept)
    with _fixture(dict(files, **V2_LAYOUT), track=sorted(files)) as root:
        rc, out, err = _call(run_setup, root, impl, init=True)
        expect(rc == 0, 'declared fixture: setup exited %d: %s' % (rc, err.strip()))
        entries = sorted(p for p in _files(root) if p.rsplit('/', 1)[-1] in ('AGENTS.md', 'CLAUDE.md', CONTRACT))
        contracts = ['docs/' + CONTRACT, 'docs/alpha/' + CONTRACT, 'docs/guides/' + CONTRACT,
                     'docs/guides/setup/' + CONTRACT]
        want = sorted(['AGENTS.md', 'CLAUDE.md'] + contracts + list(kept))
        expect(entries == want, 'declared fixture: entry files are %r' % entries)
        expect(all(_text(root, p) == t for p, t in kept.items()), 'declared fixture: the frozen pair changed')
        expect(_text(root, 'CLAUDE.md') == _region(TEMPLATE_VERSION, STUB), 'declared fixture: the root stub is not v1')
        _, block, _ = _parts(_text(root, 'AGENTS.md'), 'AGENTS.md')
        _expect_hash(block, 'declared fixture: AGENTS.md', CONTRACT_VERSION)
        expect(ROOT_CONTRACT_LINE in block.text, 'declared fixture: the root block does not link docs/CONTEXT.md')
        expect('The `.sdlc/CONTEXT.md` Folder layout' in block.text and '.sdlc/AGENTS.md' not in block.text,
               'declared fixture: the root block does not name the .sdlc/CONTEXT.md Folder layout (T-0930)')
        for path in contracts:
            text = _text(root, path)
            before, block, after = _parts(text, path)
            _expect_hash(block, 'declared fixture: ' + path, CONTRACT_VERSION)
            expect(after == '', 'declared fixture: %s has text after its block: %r' % (path, after))
            expect(not has_import(text) and not any(ln.startswith('@') for ln in text.splitlines()),
                   'declared fixture: %s holds an @ import' % path)
        working = _split_template(WORKING_CONTEXT_TEMPLATE).before
        for path, title in (('docs/alpha/' + CONTRACT, 'alpha'), ('docs/guides/setup/' + CONTRACT, 'setup')):
            before, _, _ = _parts(_text(root, path), path)
            expect(before == working.replace('<folder name>', title), 'declared fixture: %s is not the working '
                   'shape: %r' % (path, before))
        before, block, _ = _parts(_text(root, 'docs/guides/' + CONTRACT), 'docs/guides/' + CONTRACT)
        expect(before == '# guides\n\n%s\n\n' % HUB_STARTER, 'declared fixture: docs/guides is not the hub shape: %r'
               % before)
        expect('- [setup/](setup/%s)' % CONTRACT in block.text, 'declared fixture: the hub block is %r' % block.text)
        _, block, _ = _parts(_text(root, 'docs/' + CONTRACT), 'docs/' + CONTRACT)
        expect(CONTRACT_STEP3 in block.text and '- [alpha/](alpha/%s)' % CONTRACT in block.text
               and '- [guides/](guides/%s)' % CONTRACT in block.text and '- [reports/](reports/AGENTS.md)' in block.text
               and 'guides/README.md' not in block.text,
               'declared fixture: docs/CONTEXT.md block is %r' % block.text[block.text.find('3. '):])
        rc, out, err = _call(run_check, root, impl)
        expect(rc == 0, 'declared fixture: check exited %d:\n%s%s' % (rc, out, err))
        expect(resolve_entries(root) == [], 'declared fixture: entry problems %r' % resolve_entries(root))
        script = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'docs_check.py')
        p = subprocess.run([sys.executable, script, '--root', root], capture_output=True, text=True)
        bad = [ln for ln in p.stdout.splitlines() if CONTRACT in ln or ' D-7 ' in ln or ' D-13 ' in ln]
        expect(not bad, 'declared fixture: docs_check flags the folder contracts: %r' % bad)


def gate_size_targets(size):
    """docs/CONTEXT.md keeps the 60-line target of docs/AGENTS.md; a nested CONTEXT.md gets 30; the root AGENTS.md
    routes block is not counted toward the root target (T-1012)."""
    text = 'x\n' * 45
    for path, reported in (('AGENTS.md', False), ('docs/AGENTS.md', False), ('docs/' + CONTRACT, False),
                           ('docs/alpha/AGENTS.md', True), ('docs/alpha/' + CONTRACT, True)):
        note = size(Change(path, 1, 'create', 'missing', None, text, []), text)
        expect((note is not None) == reported, '%s at 45 lines: size note %r' % (path, note))
    note = size(Change('docs/' + CONTRACT, 1, 'create', 'missing', None, None, []), 'x\n' * 61)
    expect(note is not None and 'the 60-line target' in note, 'docs/CONTEXT.md at 61 lines: size note %r' % note)
    block = ROUTES_START % (ROUTES_VERSION, digest('- r\n' * 20)) + '\n' + '- r\n' * 20 + ROUTES_END + '\n'
    for authored, reported in ((50, False), (61, True)):
        text = 'x\n' * authored + block
        note = size(Change(ROUTES_PATH, 1, 'create', 'missing', None, text, []), text)
        expect((note is not None) == reported, 'root AGENTS.md with %d authored lines and a 22-line routes block: '
               'size note %r' % (authored, note))


def gate_preserve(impl):
    older = _region(TEMPLATE_VERSION, 'an older stub\n')
    user = {
        'AGENTS.md': ('# Mine\n\nkeep me\n', '# Mine\n\nkeep me\n', ''),
        'CLAUDE.md': ('# mine, no final newline', '# mine, no final newline\n', ''),
        'docs/AGENTS.md': ('# Docs\r\n\r\nWindows line endings\r\n', '# Docs\r\n\r\nWindows line endings\r\n', ''),
        'docs/CLAUDE.md': ('above\n\n' + older + '\nbelow\n', 'above\n\n', '\nbelow\n'),
        'docs/alpha/AGENTS.md': ('# Alpha by hand\n\n```\n<!-- sdlc:managed:end -->\n```\n',
                                 '# Alpha by hand\n\n```\n<!-- sdlc:managed:end -->\n```\n', ''),
    }
    files = dict((p, v[0]) for p, v in user.items())
    files.update({'docs/alpha/a.md': '# A\n', 'docs/alpha/b.md': '# B\n'})
    with _fixture(files, track=['docs/alpha/a.md', 'docs/alpha/b.md']) as root:
        rc, out, err = _call(run_setup, root, impl, init=True)
        expect(rc == 0, 'setup exited %d: %s' % (rc, err.strip()))
        for path, (orig, want_before, want_after) in user.items():
            text = _text(root, path)
            expect(text != orig, '%s: did not gain a block' % path)
            before, block, after = _parts(_without_settings(text), path)
            expect(before == want_before, '%s: bytes before the block are %r, expected %r' % (path, before, want_before))
            expect(after == want_after, '%s: bytes after the block are %r, expected %r' % (path, after, want_after))
        region = _text(root, 'docs/AGENTS.md')[len(user['docs/AGENTS.md'][1]):]
        expect('\n' not in region.replace('\r\n', ''), 'docs/AGENTS.md: block added with LF in a CRLF file')


def gate_idempotence(impl):
    rich = dict(RICH_DOCS)
    rich.update({'AGENTS.md': '# Mine\n\nkeep me\n', 'docs/AGENTS.md': '# Docs\r\n\r\nmine\r\n',
                 'docs/beta/CLAUDE.md': 'not managed, and beta has no entry\n'})
    nested = dict(RICH_DOCS, **NESTED_DOCS)  # a typed repo: create-only CONTEXT.md, INDEX.md, routes
    for label, files, track in (('empty', {}, ()), ('rich', rich, sorted(RICH_DOCS)),
                                ('declared rich', nested, sorted(nested))):
        with _fixture(files, track=track) as root:
            rc, out, err = _call(run_setup, root, impl, init=True)
            expect(rc == 0, '%s fixture: first setup exited %d: %s' % (label, rc, err.strip()))
            snap = _snapshot(root)
            rc, out, err = _call(run_setup, root, impl, dry_run=True, init=True)
            expect(rc == 0 and out == '', '%s fixture: second dry run printed a diff:\n%s' % (label, out))
            rc, out, err = _call(run_setup, root, impl, init=True)
            expect(rc == 0 and out == '', '%s fixture: second setup reported %r' % (label, out))
            expect(_snapshot(root) == snap, '%s fixture: second setup changed the tree' % label)
            rows = dict((c.path, c.row) for c in plan(root, impl) if c.row is not None)
            expect(all(r in (5, 7) for r in rows.values()), '%s fixture: second run rows %r' % (label, rows))


def _row_newer_than_v1(s):
    """Defect variant of row 3: compares a block with the v1 set, so a v2 block written by this plugin is newer."""
    return s.found.status == 'block' and s.found.block.version > TEMPLATE_VERSION


def _refresh_everything(c):
    """Defect variant: treats every change as a refresh, so setup writes without --init."""
    return True


def gate_refresh_only(impl):
    """setup without --init changes no file in an unmanaged repo and lists what --init adds;
    --init behaves as before; a repo already set up keeps refreshing without --init."""
    files = dict(RICH_DOCS, **{'AGENTS.md': '# Mine\n\nkeep me\n'})
    with _fixture(files, track=sorted(RICH_DOCS)) as root:
        snap = _snapshot(root)
        for dry in (True, False):
            rc, out, err = _call(run_setup, root, impl, dry_run=dry)
            expect(rc == 0, 'no --init (dry run %s): setup exited %d: %s' % (dry, rc, err.strip()))
            expect(out == '', 'no --init (dry run %s): setup printed %r' % (dry, out))
            expect(_snapshot(root) == snap, 'no --init (dry run %s): the fixture changed' % dry)
            for line in ('--init would append a block to AGENTS.md', '--init would create CLAUDE.md',
                         '--init would create docs/CONTEXT.md', '--init would create docs/alpha/CONTEXT.md',
                         '--init would create docs/INDEX.md', '--init would create docs/alpha/INDEX.md',
                         '--init would create docs/layout.md', '--init --mode <mode> would set agent in %s' % SETTINGS_PATH,
                         '--init would set %s in AGENTS.md' % ONBOARD_CONFIG_LINE):
                expect(line in err.splitlines(), 'no --init (dry run %s): stderr lacks %r: %r' % (dry, line, err))
        rc, out, err = _call(run_setup, root, impl, init=True, mode='factory')
        expect(rc == 0, '--init: setup exited %d: %s' % (rc, err.strip()))
        want = sorted(TYPED_BASE_FILES + TYPED_SDLC_FILES + list(RICH_DOCS)
                      + ['docs/alpha/' + CONTRACT, 'docs/alpha/INDEX.md', SETTINGS_PATH])
        expect(_files(root) == want, '--init: files are %r' % _files(root))
        before, _, _ = _parts(_text(root, 'AGENTS.md'), 'AGENTS.md')
        expect(before == '# Mine\n\nkeep me\n', '--init: AGENTS.md bytes before the block are %r' % before)
        expect('--init would' not in err, '--init: stderr still lists --init changes: %r' % err)
        _put(root, 'CLAUDE.md', _region(TEMPLATE_VERSION, 'an older stub\n'))
        _put(root, 'docs/beta/one.md', '# One\n')
        _put(root, 'docs/beta/two.md', '# Two\n')
        _git(root, 'add', '--', 'docs/beta/one.md', 'docs/beta/two.md')
        rc, out, err = _call(run_setup, root, impl)
        expect(rc == 0, 'set-up repo: setup exited %d: %s' % (rc, err.strip()))
        expect(_text(root, 'CLAUDE.md') == _region(TEMPLATE_VERSION, STUB), 'set-up repo: stale CLAUDE.md not refreshed')
        expect('updated CLAUDE.md' in out.splitlines(), 'set-up repo: setup reported %r' % out)
        expect('docs/beta/' + CONTRACT not in _files(root), 'set-up repo: created docs/beta/CONTEXT.md without --init')
        expect('--init would create docs/beta/' + CONTRACT in err.splitlines(),
               'set-up repo: stderr does not list docs/beta/CONTEXT.md: %r' % err)


def gate_row_order(impl):
    cases = [
        (1, 'AGENTS.md', None, 'create'),
        (2, 'AGENTS.md', '# x\n' + START_MARKER % (TEMPLATE_VERSION, digest('a\n')) + '\na\n', 'report'),
        (3, 'AGENTS.md', _region(TEMPLATE_VERSION + 1, 'future, and edited\n', 'future\n'), 'report'),
        (4, 'AGENTS.md', _region(TEMPLATE_VERSION, 'edited by hand\n', 'as written\n'), 'report'),
        (5, 'AGENTS.md', 'current', 'none'),
        (6, 'AGENTS.md', 'top\n' + _region(TEMPLATE_VERSION, 'older text\n') + 'bottom\n', 'replace'),
        (7, 'CLAUDE.md', '# mine\n\n@AGENTS.md\n', 'none'),
        (8, 'AGENTS.md', '# mine\n', 'append'),
    ]
    reported = {2: 'malformed', 3: 'newer', 4: 'edited'}
    for row, path, content, action in cases:
        files = dict(V1_LAYOUT, **({} if content in (None, 'current') else {path: content}))
        with _fixture(files) as root:
            if content == 'current':
                _call(run_setup, root, impl, init=True)
            before = _snapshot(root)
            got = dict((c.path, c) for c in plan(root, impl))[path]
            expect((got.row, got.action) == (row, action), 'row %d fixture: decided row %s (%s)'
                   % (row, got.row, got.action))
            rc, out, err = _call(run_setup, root, impl, init=True)
            expect(rc == 0, 'row %d fixture: setup exited %d: %s' % (row, rc, err.strip()))
            old, new = before.get(path), _snapshot(root).get(path)
            if row in (3, 4):  # the file can take a block after its text; one with a broken marker is left alone
                first = FIRST_SETTINGS.replace(ONBOARD_CONFIG_LINE, KEPT_CONFIG_LINE).encode()
                expect(first in new, 'row %d fixture: no settings in %s' % (row, path))
                new = new.replace(first, b'')
            if action in ('report', 'none'):
                expect(new == old, 'row %d fixture: %s changed' % (row, path))
            else:
                expect(new != old, 'row %d fixture: %s did not change' % (row, path))
                _, block, _ = _parts(_text(root, path), path)
                expect('Managed by SDLC onboard' in block.text, 'row %d fixture: block is not current' % row)
            if row == 2:
                expect('not set: work_root: docs/work in AGENTS.md: repair that file' in err and not _exists(root, SDLC_CONFIG_PATH),
                       'row 2 fixture: the settings are not reported as not set: %r' % err)
            if row in reported:
                expect('%s %s' % (reported[row], path) in err, 'row %d fixture: not reported: %r' % (row, err))
            if row == 4:
                rc, out, err = _call(run_setup, root, impl, force=True, init=True)
                _, block, _ = _parts(_text(root, path), path)
                expect(rc == 0 and 'Managed by SDLC onboard' in block.text, 'row 4: --force did not replace')


def gate_malformed_markers(impl):
    old = '# Mine\n\n' + _region(TEMPLATE_VERSION, 'an older block\n') + '\ntail\n'
    with _fixture({'AGENTS.md': old}) as root:
        rc, out, err = _call(run_setup, root, impl, init=True)
        before, block, after = _parts(_without_settings(_text(root, 'AGENTS.md')), 'AGENTS.md')
        expect(rc == 0 and before == '# Mine\n\n' and after == '\ntail\n', 'well-formed block: outside bytes changed')
        expect(ROLE_LINE in block.text, 'well-formed block: not replaced with the current template')
        _expect_hash(block, 'AGENTS.md')
    fenced = '# Mine\n\n```markdown\n' + START_MARKER % (TEMPLATE_VERSION, digest('x\n')) + '\nx\n```\n'
    with _fixture(dict(V2_LAYOUT, **{'AGENTS.md': fenced})) as root:
        rc, out, err = _call(run_setup, root, impl, init=True)
        text = _text(root, 'AGENTS.md')
        expect(rc == 0 and text.startswith(fenced) and text != fenced,
               'a start marker inside a code fence was not ordinary text: %r' % err)
    start = START_MARKER % (TEMPLATE_VERSION, digest('a\n')) + '\n'
    bad = [
        ('start marker with no end marker', '# Mine\n\n' + start + 'a\n'),
        ('end marker with no start marker', '# Mine\n\na\n' + END_MARKER + '\n'),
        ('two blocks', _region(TEMPLATE_VERSION, 'a\n') + _region(TEMPLATE_VERSION, 'b\n')),
        ('start marker with no hash', '<!-- sdlc:managed:start v1 -->\na\n' + END_MARKER + '\n'),
    ]
    for label, content in bad:
        with _fixture(dict(V2_LAYOUT, **{'AGENTS.md': content})) as root:
            rc, out, err = _call(run_setup, root, impl, init=True)
            expect(_text(root, 'AGENTS.md') == content, '%s: the file changed' % label)
            expect('malformed AGENTS.md' in err, '%s: not reported: %r' % (label, err))
            rc, out, err = _call(run_check, root, impl)
            expect(rc != 0 and 'malformed AGENTS.md\n' in out, '%s: check printed %r' % (label, out))


def gate_entry_resolver(resolve):
    good = {'AGENTS.md': '# A\n[sub](sub/AGENTS.md)\n[web](https://x.y/z) [anchor](#top)\n```\n[fenced](nope.md)\n```\n',
            'CLAUDE.md': '@AGENTS.md\n', 'sub/AGENTS.md': '# S\n[up](../AGENTS.md#a)\n',
            'sub/CLAUDE.md': '@AGENTS.md\n', 'ctx/CONTEXT.md': '# C\n[up](../AGENTS.md)\n', 'mixed/CONTEXT.md': '# M\n', 'mixed/AGENTS.md': '# M\n'}
    tracked = tuple(good)
    with _fixture(good, tracked) as root:
        expect(resolve(root) == [], 'positive fixture reported %r' % resolve(root))
    bad = [('no CLAUDE.md', {'sub/CLAUDE.md': None}, 'no-import sub/CLAUDE.md'),
           ('CLAUDE.md without the import', {'sub/CLAUDE.md': '# mine\n'}, 'no-import sub/CLAUDE.md'),
           ('broken link', {'AGENTS.md': '[gone](missing.md)\n'}, 'broken-link AGENTS.md: missing.md'),
           ('broken import', {'CLAUDE.md': '@AGENTS.md\n@nope.md\n'}, 'broken-link CLAUDE.md: nope.md'),
           ('broken CONTEXT.md link', {'ctx/CONTEXT.md': '[gone](gone.md)\n'}, 'broken-link ctx/CONTEXT.md: gone.md')]
    for label, change, want in bad:
        files = dict(good)
        for k, v in change.items():
            if v is None:
                del files[k]
            else:
                files[k] = v
        with _fixture(files, tuple(files)) as root:
            expect(want in resolve(root), '%s: expected %r, got %r' % (label, want, resolve(root)))


def gate_check_mode(impl):
    """check labels each file, in an undeclared repo (the v1 set) and a declared one (the v2 set)."""
    for label, seed, base, docs, stub, version in (
            ('undeclared', V1_LAYOUT, BASE_FILES, 'docs/AGENTS.md', 'docs/CLAUDE.md', TEMPLATE_VERSION),
            ('declared', V2_LAYOUT, CONTRACT_BASE_FILES, 'docs/' + CONTRACT, None, CONTRACT_VERSION)):
        _gate_check_mode(impl, label, seed, base, docs, stub, version)


def _gate_check_mode(impl, set_label, seed, base, docs, stub, version):
    with _fixture(seed) as root:
        _call(run_setup, root, impl, init=True, mode='factory')
        snap = _snapshot(root)
        rc, out, err = _call(run_check, root, impl)
        want = (['current %s' % p for p in base if p != LAYOUT_PATH] + ['present ' + LAYOUT_PATH]
                + ['current ' + SETTINGS_PATH])
        expect(rc == 0, '%s current fixture: check exited %d:\n%s%s' % (set_label, rc, out, err))
        expect(sorted(out.splitlines()) == sorted(want), '%s current fixture: check printed %r' % (set_label, out))
        expect(_snapshot(root) == snap, '%s current fixture: check wrote to the tree' % set_label)

    def stale(root):
        _put(root, 'docs/guide.md', '# Guide\n')
        _git(root, 'add', '-f', '--', 'docs/guide.md')

    def edited(root):
        text = _text(root, 'AGENTS.md')
        _put(root, 'AGENTS.md', text.replace('Handoff files follow', 'Handoff files always follow'))

    def newer(root):
        _put(root, 'AGENTS.md', _region(version + 1, 'from a later plugin\n'))

    def remove(path):
        return lambda root: os.remove(os.path.join(root, *path.split('/')))

    cases = [
        ('stale', docs, stale),
        ('edited', 'AGENTS.md', edited),
        ('missing', stub or docs, remove(stub or docs)),
        ('missing', LAYOUT_PATH, remove(LAYOUT_PATH)),
        ('unmanaged', 'CLAUDE.md', lambda root: _put(root, 'CLAUDE.md', '# mine\n')),
        ('newer', 'AGENTS.md', newer),
        ('malformed', 'AGENTS.md', lambda root: _put(root, 'AGENTS.md', END_MARKER + '\n')),
    ]
    for label, path, mutate in cases:
        with _fixture(seed) as root:
            _call(run_setup, root, impl, init=True)
            mutate(root)
            snap = _snapshot(root)
            rc, out, err = _call(run_check, root, impl)
            expect(rc != 0, '%s %s fixture: check exited 0:\n%s' % (set_label, label, out))
            expect('%s %s' % (label, path) in out.splitlines(), '%s %s fixture: check printed %r' % (set_label, label, out))
            expect(_snapshot(root) == snap, '%s %s fixture: check wrote to the tree' % (set_label, label))


def _declare_only(text, agent=FACTORY):
    """Defect variant: writes the declaration alone, dropping every other key."""
    return _declare_agent(None, agent)


def _settings_overwriting(root, local=False, mode=None):
    """Defect variant: declares the factory over an agent the repository set."""
    c = settings_change(root, local, mode)
    if c.label != 'other':
        return c
    return c._replace(action='replace', notes=[], new=c.old.replace(json.loads(c.old)['agent'], FACTORY))


def _settings_only_factory_current(root, local=False, mode=None):
    """Defect variant: counts only the factory as a current session agent."""
    c = settings_change(root, local, mode)
    if c.label == 'current' and json.loads(c.old)['agent'] != FACTORY:
        return c._replace(label='other')
    return c


def _settings_relabel(label, as_label):
    def variant(root, local=False, mode=None):
        c = settings_change(root, local, mode)
        return c._replace(label=as_label) if c.label == label else c
    return variant


@contextlib.contextmanager
def _backend(name):
    saved = os.environ.get('SDLC_BACKEND')
    os.environ['SDLC_BACKEND'] = name
    try:
        yield
    finally:
        if saved is None:
            os.environ.pop('SDLC_BACKEND', None)
        else:
            os.environ['SDLC_BACKEND'] = saved


def _gate_agent_mode(impl):
    """T-0816: setup --init --mode writes that mode's session agent (--local too); check names the mode; an
    unknown mode is refused before any write; an agent the repository set is kept and --mode said not to apply."""
    for mode, agent in sorted(MODES.items()):
        with _fixture() as root:
            rc, out, err = _call(run_setup, root, impl, init=True, mode=mode)
            expect(rc == 0, '--mode %s: setup exited %d: %s' % (mode, rc, err.strip()))
            expect(SETTINGS_PATH in _files(root) and json.loads(_text(root, SETTINGS_PATH)) == {'agent': agent},
                   '--mode %s: %s not written: %r' % (mode, SETTINGS_PATH, _files(root)))
            rc, out, err = _call(run_check, root, impl)
            expect('current %s' % SETTINGS_PATH in out.splitlines(), '--mode %s: check printed %r' % (mode, out))
            expect('agent: mode %s in %s' % (mode, SETTINGS_PATH) in err.splitlines(),
                   '--mode %s: check stderr is %r' % (mode, err))
    with _fixture() as root:
        rc, out, err = _call(run_setup, root, impl, init=True, local=True, mode='live')
        expect(LOCAL_SETTINGS_PATH in _files(root) and json.loads(_text(root, LOCAL_SETTINGS_PATH)) == {'agent': MODES['live']},
               '--mode live --local: %s not written: %r' % (LOCAL_SETTINGS_PATH, _files(root)))
    with _fixture() as root:
        snap = _snapshot(root)
        for dry in (True, False):
            rc, out, err = _call(run_setup, root, impl, init=True, dry_run=dry, mode='bogus')
            expect(rc != 0 and out == '', 'unknown mode (dry run %s): setup exited %d and printed %r' % (dry, rc, out))
            expect('onboard.py: unknown mode bogus' in err, 'unknown mode (dry run %s): stderr is %r' % (dry, err))
            expect(_snapshot(root) == snap, 'unknown mode (dry run %s): the fixture changed' % dry)
    for path in (SETTINGS_PATH, LOCAL_SETTINGS_PATH):
        mine = '{"agent": "mine", "model": "x"}\n'
        with _fixture({path: mine}) as root:
            snap = _snapshot(root)
            for dry in (True, False):  # T-1400: a mode that did not apply is a failure, and nothing is written
                rc, out, err = _call(run_setup, root, impl, init=True, dry_run=dry, mode='hybrid')
                expect(rc == 1 and out == '' and _snapshot(root) == snap, 'kept agent with --mode (dry run %s): exit %d, wrote %r' % (dry, rc, _files(root)))
            expect('agent: kept mine in %s; --mode hybrid did not apply' % path in err.splitlines(),
                   'kept agent with --mode: stderr is %r' % err)


def gate_agent_setting(impl):
    _gate_agent_setting(impl)
    _gate_agent_mode(impl)
    with _backend('codex'), _fixture() as root:
        rc, out, err = _call(run_setup, root, impl, init=True)
        expect(rc == 0, 'codex: setup exited %d: %s' % (rc, err.strip()))
        expect(not [f for f in _files(root) if f.startswith('.claude/')], 'codex: wrote %r' % _files(root))
        expect([ln for ln in err.splitlines() if ln.startswith('agent:')] == [CODEX_AGENT_NOTE],
               'codex: stderr is %r' % err)


def _gate_agent_setting(impl):
    """setup --init --mode factory declares the factory in .claude/settings.json (--local: settings.local.json), keeps every
    other key and an existing agent value, leaves malformed JSON alone; check labels the declaration."""
    with _fixture() as root:
        rc, out, err = _call(run_setup, root, impl, init=True, mode='factory')
        expect(rc == 0, 'empty fixture: setup exited %d: %s' % (rc, err.strip()))
        expect(SETTINGS_PATH in _files(root) and json.loads(_text(root, SETTINGS_PATH)) == {'agent': FACTORY},
               'empty fixture: %s not written: %r' % (SETTINGS_PATH, _files(root)))
        expect('created %s' % SETTINGS_PATH in out.splitlines(), 'empty fixture: setup printed %r' % out)
        rc, out, err = _call(run_check, root, impl)
        expect('current %s' % SETTINGS_PATH in out.splitlines(), 'current fixture: check printed %r' % out)
        os.remove(os.path.join(root, *SETTINGS_PATH.split('/')))
        rc, out, err = _call(run_check, root, impl)
        expect(rc == 0 and 'missing %s' % SETTINGS_PATH in out.splitlines() and _command('mode', 'factory') in err,
               'missing declaration: check exited %d and printed %r' % (rc, out))
    with _fixture() as root:
        rc, out, err = _call(run_setup, root, impl, init=True, mode='factory', local=True)
        expect(rc == 0, '--local: setup exited %d: %s' % (rc, err.strip()))
        expect(LOCAL_SETTINGS_PATH in _files(root) and json.loads(_text(root, LOCAL_SETTINGS_PATH)) == {'agent': FACTORY},
               '--local: %s not written: %r' % (LOCAL_SETTINGS_PATH, _files(root)))
        expect(SETTINGS_PATH not in _files(root), '--local: wrote %s' % SETTINGS_PATH)
        rc, out, err = _call(run_check, root, impl)
        expect('current %s' % LOCAL_SETTINGS_PATH in out.splitlines(), '--local: check printed %r' % out)
    shared = '{\n  "permissions": {"allow": ["Bash(ls:*)"]},\n  "env": {"A": "1"}\n}\n'
    with _fixture({SETTINGS_PATH: shared}) as root:
        rc, out, err = _call(run_setup, root, impl, dry_run=True)
        expect('--init --mode <mode> would set agent in %s' % SETTINGS_PATH in err.splitlines(),
               'no --init: stderr lacks the agent line: %r' % err)
        rc, out, err = _call(run_check, root, impl)
        expect('missing "agent" in %s' % SETTINGS_PATH in out.splitlines(), 'missing fixture: check printed %r' % out)
        rc, out, err = _call(run_setup, root, impl, dry_run=True, init=True, mode='factory')
        expect('+  "agent": "%s",' % FACTORY in out.splitlines(), '--dry-run --init: diff lacks the agent: %r' % out)
        expect(_text(root, SETTINGS_PATH) == shared, '--dry-run --init: wrote %s' % SETTINGS_PATH)
        rc, out, err = _call(run_setup, root, impl, init=True, mode='factory')
        want = dict(json.loads(shared), agent=FACTORY)
        expect(json.loads(_text(root, SETTINGS_PATH)) == want, 'other keys: %s is %r' % (SETTINGS_PATH, _text(root, SETTINGS_PATH)))
    for path in (SETTINGS_PATH, LOCAL_SETTINGS_PATH):
        mine = '{"agent": "mine", "model": "x"}\n'
        with _fixture({path: mine}) as root:
            rc, out, err = _call(run_setup, root, impl, init=True)
            expect(rc == 0, 'kept agent: setup exited %d: %s' % (rc, err.strip()))
            expect(_text(root, path) == mine, 'kept agent: %s changed to %r' % (path, _text(root, path)))
            expect('agent: kept mine in %s' % path in err.splitlines(), 'kept agent: stderr is %r' % err)
            expect(not [f for f in _files(root) if f.startswith('.claude/') and f != path],
                   'kept agent: wrote another settings file: %r' % _files(root))
            rc, out, err = _call(run_check, root, impl)
            expect('other %s' % path in out.splitlines(), 'other fixture: check printed %r' % out)
    with _fixture({SETTINGS_PATH: '{"agent": '}) as root:
        rc, out, err = _call(run_setup, root, impl, init=True)
        expect(_text(root, SETTINGS_PATH) == '{"agent": ', 'malformed: %s changed' % SETTINGS_PATH)
        expect(any(ln.startswith('malformed %s' % SETTINGS_PATH) for ln in err.splitlines()),
               'malformed: stderr is %r' % err)


def _route_warnings_naming_agents(root):
    """Defect variant: the warning names AGENTS.md whatever file named the skill."""
    return [re.sub(r'^warning: \S+ names', 'warning: AGENTS.md names', w) for w in route_warnings(root)]


def gate_route_warning(warner):
    """check warns on stderr when an AGENTS.md names a repo skill in prose that yields no route (the T-0672
    form), stays quiet for a routing bullet, and keeps the same exit status either way. T-0920: the warning names
    the file, so a CONTEXT.md that names the skill is named."""
    skill = '.agents/skills/recipe/SKILL.md'
    prose = ('# Repo\n\n- Models live in `src/a.json` (the `src/run.sh` rows mirror it), with the consumer '
             'explanation in `%s`. `src/check.py` checks them.\n' % skill)
    bullet = '# Repo\n\n- `src/styles/` uses `%s`\n' % skill
    want = 'warning: AGENTS.md names %s but no skill route resolves; see steps.py routes' % skill
    runs = []
    for agents in (prose, bullet):
        with _fixture({'AGENTS.md': agents, skill: 'x\n'}) as root:
            runs.append(_call(run_check, root, None, warner=warner))
    (rc1, _, err1), (rc2, _, err2) = runs
    expect(want in err1.splitlines(), 'prose fixture: check stderr %r has no route warning' % err1)
    expect('no skill route' not in err2, 'routing bullet fixture: check warned %r' % err2)
    expect(rc1 == rc2, 'the warning changed the exit status: %d vs %d' % (rc1, rc2))
    with _fixture({'AGENTS.md': '# Repo\n', 'docs/x/' + CONTRACT: prose, skill: 'x\n'}) as root:
        rc, _, err = _call(run_check, root, None, warner=warner)
    want = 'warning: docs/x/%s names %s but no skill route resolves; see steps.py routes' % (CONTRACT, skill)
    expect(want in err.splitlines(), 'CONTEXT.md fixture: check stderr %r does not name the CONTEXT.md' % err)


def _render_without_starter(model):
    return collections.OrderedDict((p, t._replace(before='', after='')) for p, t in render_templates(model).items())


def _render_with_run_counter():
    counter = itertools.count(1)

    def render(model):
        out = render_templates(model)
        t = out['AGENTS.md']
        out['AGENTS.md'] = t._replace(block=t.block + 'Run %d.\n' % next(counter))
        return out
    return render


def _wrap_writing_outside(block, version=TEMPLATE_VERSION):
    return '<!-- written by onboard -->\n' + wrap_block(block, version)


def _relabel(row, label):
    labels = dict(LABELS)
    labels[row] = label
    return labels


def _swap_rows(rows, a, b):
    rows = list(rows)
    ia = [r for r, _ in rows].index(a)
    ib = [r for r, _ in rows].index(b)
    rows[ia], rows[ib] = rows[ib], rows[ia]
    return tuple(rows)


# The lane line of the root block (T-0228): a block with the old route text is stale by TEXT (row 6), so setup replaces
# it with no version bump (TEMPLATE_VERSION is shared with tickets.py's router blocks, so a bump would make every
# router block stale); a hand-edited block stays edited and is not overwritten without --force.
OLD_ROUTE = '`/sdlc:chain`, `/sdlc:fix`, or `/sdlc:build`'
LANE_LINE = 'Pick the lane first with `steps.py lane <task dir>`'


def _render_old_route(model):
    out = render_templates(model)
    t = out['AGENTS.md']
    block = t.block.replace(LANE_LINE, 'Plan, build, and verify work runs through SDLC: ' + OLD_ROUTE
                            + ' (' + LANE_LINE + ')')
    out['AGENTS.md'] = t._replace(block=block)
    return out


def gate_lane_text(impl):
    old_block = ('## Work records\n\n- Plan, build, and verify work runs through SDLC: ' + OLD_ROUTE
                 + ', which launch roles with `run.sh`.\n')
    stale = '# Mine\n\n' + _region(TEMPLATE_VERSION, old_block) + '\ntail\n'
    with _fixture({'AGENTS.md': stale}) as root:
        rc, out, err = _call(run_check, root, impl)
        expect('stale AGENTS.md' in out + err, 'a block with the old route is not reported stale: %r' % (out + err))
        rc, out, err = _call(run_setup, root, impl, init=True)
        _, block, _ = _parts(_text(root, 'AGENTS.md'), 'AGENTS.md')
        expect(rc == 0 and block.version == TEMPLATE_VERSION, 'the old block is not replaced by the current version')
        expect(LANE_LINE in block.text and OLD_ROUTE not in block.text, 'the replaced block does not route by the lane')
        expect('solo' in block.text and ROLE_LINE in block.text, 'the replaced block lost the solo default or the role line')
    edited = '# Mine\n\n' + _region(TEMPLATE_VERSION, 'edited by hand\n', old_block) + '\ntail\n'
    with _fixture({'AGENTS.md': edited}) as root:
        rc, out, err = _call(run_setup, root, impl, init=True)
        expect('edited AGENTS.md' in out + err, 'a hand-edited block is not reported edited: %r' % (out + err))
        expect('edited by hand' in _text(root, 'AGENTS.md'), 'a hand-edited block was overwritten without --force')


def _render_without_talk(model):
    """Defect variant: the typed root block without the talk section, as template 4 wrote it."""
    out = render_templates(model)
    out['AGENTS.md'] = out['AGENTS.md']._replace(block=out['AGENTS.md'].block.replace(TALK_SECTION, ''))
    return out


def gate_talk_block(impl):
    """T-1163: a typed setup writes the talk block into the root block once, the scope sentence outside its markers, with
    or without a .sdlc/ folder; a v4 root block (no talk section) is reported stale and refreshed to v5 with the bytes
    outside it kept; a hand-edited v5 block is reported edited and left unchanged."""
    with _fixture({}) as root:
        rc, out, err = _call(run_setup, root, impl, init=True)
        expect(rc == 0, 'typed init: setup exited %d: %s' % (rc, err.strip()))
        before, block, after = _parts(_text(root, 'AGENTS.md'), 'AGENTS.md')
        _expect_hash(block, 'AGENTS.md', TYPED_VERSION)
        expect(block.text.endswith(TALK_SECTION) and block.text.count(TALK_BLOCK) == 1,
               'typed init: the root block does not end with the talk section: %r' % block.text[-300:])
        scope = 'never role reports, handoffs or files.'
        expect(-1 < block.text.find(scope) < block.text.find(TALK_BLOCK), 'typed init: the scope sentence is not before the markers')
        v4 = block.text.replace(TALK_SECTION, '').replace('template %d.' % TYPED_VERSION, 'template 4.')
        _put(root, 'AGENTS.md', before + _region(4, v4) + after)
        rc, out, err = _call(run_check, root, impl)
        expect(rc == 1 and 'stale AGENTS.md' in out.splitlines(), 'v4 root block: check did not report it stale: %r' % out)
        rc, out, err = _call(run_setup, root, impl)
        expect(rc == 0, 'v4 root block: setup exited %d: %s' % (rc, err.strip()))
        b2, block2, a2 = _parts(_text(root, 'AGENTS.md'), 'AGENTS.md')
        expect((b2, a2) == (before, after), 'v4 root block: bytes outside the block changed on refresh')
        _expect_hash(block2, 'AGENTS.md', TYPED_VERSION)
        expect(block2.text == block.text, 'v4 root block: refreshed block is not the v5 block')
        edited = block.text.replace('1. Open with the result', '1. Open with anything')
        _put(root, 'AGENTS.md', before + _region(TYPED_VERSION, edited, block.text) + after)
        snap = _text(root, 'AGENTS.md')
        rc, out, err = _call(run_setup, root, impl)
        expect('edited AGENTS.md' in err, 'hand-edited v5 block: not reported edited: %r' % err)
        expect(_text(root, 'AGENTS.md') == snap, 'hand-edited v5 block: overwritten without --force')
    model = Model('demo', [], [], [], False, declared=True, typed=True)
    for tickets in ('.sdlc/', None):
        got = impl.render(model._replace(tickets=tickets))['AGENTS.md'].block
        expect(got.endswith(TALK_SECTION), 'tickets %r: the root block does not end with the talk section' % tickets)


def _render_factory_always(model):
    """Defect variant: the root block ignores the session mode."""
    return render_templates(model._replace(mode='factory'))


def _render_live_for_factory(model):
    """Defect variant: a factory session gets the live block."""
    return render_templates(model._replace(mode='live' if model.mode == 'factory' else model.mode))


def _mode_block(root, what):
    return _parts(_text(root, 'AGENTS.md'), what)[1].text


def gate_session_mode(impl):
    """T-1183: setup --init --mode M renders M's Work records section in the typed root block and a later plain setup
    keeps it (the mode is read back from settings); the factory block is the no-mode render, byte for byte (control);
    live and hybrid differ from it only inside Work records; settings.local.json wins over settings.json; another agent
    or Codex keeps the factory block; check names the block's mode and reports a factory block under a live agent as
    stale with a mismatch line, and a refresh fixes it; switching back to factory restores the factory bytes."""
    base = render_templates(Model('demo', [], [], [], False, declared=True, typed=True))['AGENTS.md'].block
    expect(base == _split_template(ROOT_TYPED_TEMPLATE).block.replace('<N>', str(TYPED_VERSION))
           and impl.render(Model('demo', [], [], [], False, declared=True, typed=True))['AGENTS.md'].block == base,
           'factory control: the no-mode typed root block is not ROOT_TYPED_TEMPLATE byte for byte')
    live = impl.render(Model('demo', [], [], [], False, declared=True, typed=True, mode='live'))['AGENTS.md'].block
    expect(all(k in live for k in ('\n- `.sdlc/roadmap.md` is generated', '\n- Do not move or rewrite')) and 'Pick the lane first' not in live,
           'live: the Work records section keeps the factory routing or drops a kept line')
    head, tail = base[:base.index('## Work records\n')], base[base.index(TALK_SECTION):]
    blocks = {}
    for mode in ('factory', 'hybrid', 'live'):
        with _fixture() as root:
            full = 'factory' if mode == 'live' else mode  # a first setup as live is light (gate_light), so live is a switch here
            rc, out, err = _call(run_setup, root, impl, init=True, mode=full)
            expect(rc == 0, '--mode %s: setup exited %d: %s' % (mode, rc, err.strip()))
            if full != mode:
                _put(root, SETTINGS_PATH, '{"agent": "sdlc:live"}\n')
                expect(_call(run_setup, root, impl)[0] == 0, 'the switch to live failed')
            text = _mode_block(root, '--mode %s' % mode)
            blocks[mode] = text
            expect(block_mode(_text(root, 'AGENTS.md')) == mode, '--mode %s: the root block is mode %s'
                   % (mode, block_mode(_text(root, 'AGENTS.md'))))
            expect(text.startswith(head) and text.endswith(tail),
                   '--mode %s: the block differs outside Work records' % mode)
            snap = _snapshot(root)
            rc, out, err = _call(run_setup, root, impl, dry_run=True)
            expect(rc == 0 and out == '', '--mode %s: a plain setup changes the block: %r' % (mode, out))
            rc, out, err = _call(run_setup, root, impl)
            expect(rc == 0 and _snapshot(root) == snap, '--mode %s: a plain setup wrote %r' % (mode, out))
            rc, out, err = _call(run_check, root, impl)
            expect(rc == 0 and 'current AGENTS.md' in out.splitlines(), '--mode %s: check exited %d: %r' % (mode, rc, out))
            expect('block: mode %s in AGENTS.md' % mode in err.splitlines() and 'differs' not in err,
                   '--mode %s: check stderr is %r' % (mode, err))
    expect(len({blocks['factory'], blocks['hybrid'], blocks['live']}) == 3, 'the three modes render the same block')
    with _fixture() as root:
        rc, out, err = _call(run_setup, root, impl, init=True, mode='factory')
        factory = _mode_block(root, 'explicit factory')
        expect(factory == blocks['factory'], 'factory control: factory bytes changed')
        _put(root, SETTINGS_PATH, '{"agent": "%s"}\n' % MODES['live'])
        rc, out, err = _call(run_check, root, impl)
        expect(rc == 1 and 'stale AGENTS.md' in out.splitlines(), 'mismatch: check did not report stale: %d %r' % (rc, out))
        expect("block: mode factory in AGENTS.md differs from the declared agent's mode live" in err.splitlines(),
               'mismatch: check stderr is %r' % err)
        rc, out, err = _call(run_setup, root, impl)
        expect(rc == 0 and _mode_block(root, 'refresh to live') == blocks['live'], 'mismatch: refresh did not render live')
        _put(root, LOCAL_SETTINGS_PATH, '{"agent": "%s"}\n' % MODES['hybrid'])
        rc, out, err = _call(run_setup, root, impl)
        expect(_mode_block(root, 'local hybrid') == blocks['hybrid'], 'settings.local.json did not win over settings.json')
        os.remove(os.path.join(root, '.claude', 'settings.local.json'))
        _put(root, SETTINGS_PATH, '{"agent": "%s"}\n' % FACTORY)
        rc, out, err = _call(run_setup, root, impl)
        expect(_mode_block(root, 'back to factory') == factory, 'back to factory: the factory bytes are not restored')
    with _fixture({SETTINGS_PATH: '{"agent": "mine"}\n'}) as root:
        rc, out, err = _call(run_setup, root, impl, init=True)
        expect(_mode_block(root, 'other agent') == blocks['factory'], 'another agent: not the factory block')
    with _backend('codex'), _fixture({SETTINGS_PATH: '{}\n'}) as root:
        rc, out, err = _call(run_setup, root, impl, init=True, mode='live')
        expect(rc == 1 and _files(root) == [SETTINGS_PATH] and 'Codex has no setting' in err, 'codex --mode live: exit %d %r' % (rc, err))
        rc, out, err = _call(run_setup, root, impl, init=True)
        expect(UNSET_NOTE in _mode_block(root, 'codex'), 'codex: a mode was chosen')
        current = _text(root, 'AGENTS.md')
        for skill in ('onboard', 'fix', 'chain'):
            commands = '`/sdlc:%s` in Claude Code or `$sdlc:%s` in Codex' % (skill, skill)
            expect(commands in current, 'codex: missing host commands for ' + skill)
        expect('Only Claude Code saves a session mode.' in current, 'codex: missing limit on saved modes')
        before, block, after = _parts(current, 'codex')
        old = block.text.replace(UNSET_NOTE, 'No session mode has been chosen. Run `/sdlc:onboard` to choose one.\n')
        _put(root, 'AGENTS.md', '# Mine\n' + before + _region(block.version, old) + after + 'Tail.\n')
        rc, out, err = _call(run_setup, root, impl)
        expect(rc == 0 and _text(root, 'AGENTS.md') == '# Mine\n' + current + 'Tail.\n',
               'codex: refresh lost the unset mode or owner text')
    with _fixture(dict(V1_LAYOUT, **{SETTINGS_PATH: '{"agent": "%s"}\n' % MODES['live']})) as root:
        rc, out, err = _call(run_setup, root, impl, init=True)
        rc, out, err = _call(run_check, root, impl)
        expect(rc == 0 and not [ln for ln in err.splitlines() if ln.startswith('block:')],
               'v1 repo with a live agent: check exited %d with stderr %r' % (rc, err))
    model = Model('demo', [], [], [], False, declared=True, typed=True, tickets=None)
    for mode in ('hybrid', 'live'):
        got = render_templates(model._replace(mode=mode))['AGENTS.md'].block
        m = BLOCK_MODE_RE.search(got)
        expect(got.endswith(TALK_SECTION) and m and m.group(1) == mode,
               'tickets None, %s: the root block lost its talk section or its mode line' % mode)


def _render_layout(model, roadmap, notes, archive):
    return render_templates(model._replace(roadmap=roadmap, notes=notes, archive=archive))


def _render_topics_always(model):
    return _render_layout(model, '.sdlc/tickets/roadmap.md', '.sdlc/notes/notes.md', '.sdlc/work/archive/')


def _render_flat_always(model):
    return _render_layout(model, '.sdlc/roadmap.md', '.sdlc/notes.md', '.sdlc/archive/')


def gate_layout_variant(impl):
    flat = _split_template(ROOT_AGENTS_TEMPLATE).block.replace('<N>', str(TEMPLATE_VERSION))
    with _fixture(dict(V1_LAYOUT, **{'.sdlc/config': 'layout: flat\n'})) as root:  # an existing flat repo (T-0814)
        rc, out, err = _call(run_setup, root, impl, init=True)
        _, block, _ = _parts(_text(root, 'AGENTS.md'), 'AGENTS.md')
        expect(rc == 0 and block.text == flat, 'a flat repo does not get the unsubstituted root block')
        rc, out, err = _call(run_check, root, impl)
        expect('current AGENTS.md' in out.splitlines(), 'flat AGENTS.md is not current: %r' % (out + err))
    with _fixture(dict(V1_LAYOUT, **{'.sdlc/config': 'ticket_root: tickets\nlayout: topics\n'})) as root:
        rc, out, err = _call(run_setup, root, impl, init=True)
        _, block, _ = _parts(_text(root, 'AGENTS.md'), 'AGENTS.md')
        expect(rc == 0 and '.sdlc/tickets/roadmap.md' in block.text and '.sdlc/roadmap.md' not in block.text,
               'a topics repo block does not name .sdlc/tickets/roadmap.md only')
        expect('.sdlc/notes/notes.md' in block.text and '.sdlc/work/archive/' in block.text
               and '.sdlc/notes.md' not in block.text and '.sdlc/archive/' not in block.text,
               'a topics repo block does not name .sdlc/notes/notes.md and .sdlc/work/archive/ only')
        expect(block.version == TEMPLATE_VERSION, 'topics block is v%d' % block.version)
        rc, out, err = _call(run_check, root, impl)
        expect('current AGENTS.md' in out.splitlines(), 'topics AGENTS.md is not current: %r' % (out + err))
    with _fixture(dict(V1_LAYOUT, **{'.sdlc/config': 'work_root: docs/work\n'})) as root:  # T-0625: work root paths
        rc, out, err = _call(run_setup, root, impl, init=True)
        _, block, _ = _parts(_text(root, 'AGENTS.md'), 'AGENTS.md')
        expect(rc == 0 and '`docs/work/ROADMAP.md` is generated' in block.text
               and 'notes go to `docs/work/NOTES.md`' in block.text and 'into `docs/work/archive/`' in block.text
               and '`docs/work/` holds SDLC tickets' in block.text
               and '.sdlc/roadmap.md' not in block.text and '.sdlc/notes.md' not in block.text,
               'a work_root repo block does not name docs/work/ROADMAP.md, docs/work/NOTES.md and docs/work/archive/')
        rc, out, err = _call(run_check, root, impl)
        expect('current AGENTS.md' in out.splitlines(), 'work_root AGENTS.md is not current: %r' % (out + err))


# The lane-root and ticket-root lines of the root block (T-0607): rendered from wtroot.root() and
# tickets.layout_paths(), so a bare clone and a tickets/ ticket root get their real paths.
DEFAULT_LANES = Model._field_defaults['lanes']


def _render_default_paths(model):
    return render_templates(model._replace(lanes=DEFAULT_LANES, tickets='.sdlc/'))


def _render_sdlc_always(model):
    return render_templates(model._replace(tickets=model.tickets or '.sdlc/'))


def _root_block(root, impl):
    model = build_model(root, _parse_layout_text(LAYOUT_TEMPLATE, LAYOUT_PATH), list_documents(root))
    return impl.render(model)['AGENTS.md'].block


def gate_block_paths(impl):
    # Split a project with only historical notes. Neither the stale singleton nor
    # the last historical month is where a new note belongs.
    import pathlib
    import tickets
    with _fixture({'docs/layout.md': LAYOUT_TEMPLATE, '.sdlc/config': 'work_root: docs/work\n',
                   'docs/work/NOTES.md': '## January (2020-01-01)\n- note: Old\n'}) as root:
        state = pathlib.Path(root, '.sdlc')
        rc, out, err = _call(run_setup, root, impl, init=True)
        expect(rc == 0 and 'notes go to `docs/work/NOTES.md`' in _text(root, 'AGENTS.md'), out + err)
        roots.split_notes(roots.resolve(state), True)
        tickets.cmd_roadmap(state)
        rc, out, err = _call(run_setup, root, impl)
        block = _mode_block(root, 'monthly notes')
        expect(rc == 0 and 'docs/work/NOTES-YYYY-MM.md' in block and 'docs/work/NOTES.md' not in block
               and 'NOTES-2020-01.md' not in block, 'setup missed the monthly notes pattern: %s' % (out + err))
        before = _snapshot(root)
        rc, out, err = _call(run_setup, root, impl)
        expect(rc == 0 and _snapshot(root) == before, 'second monthly setup changed files: %s' % (out + err))
        tickets.append_notes(state, 'T-0002', 'Now', [('note', 'Current')])
        before = _snapshot(root)
        rc, out, err = _call(run_setup, root, impl)
        expect(rc == 0 and _snapshot(root) == before, 'a new month changed setup: %s' % (out + err))

    with _fixture({'.sdlc/config': ''}) as root:
        block = _root_block(root, impl)
        expect('`%s`' % DEFAULT_LANES in block and '`.sdlc/` holds SDLC tickets' in block,
               'a default repo block does not name ../<repo>.wt/ and .sdlc/')
        expect('holds SDLC tickets and their task plans (plan docs under review go to `docs/planning/`)' in block,
               'the block does not say where plans go')
        # a bare clone with lanes beside it (gen-ui-kit: <dir>/.bare, <dir>/lanes/<lane>)
        _git(root, '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-q', '--allow-empty', '-m', 'x')
        kit = os.path.join(os.path.dirname(root), 'kit')
        _git(root, 'clone', '-q', '--bare', root, os.path.join(kit, '.bare'))
        lane = os.path.join(kit, 'lanes', 'lane-a')
        _git(os.path.join(kit, '.bare'), 'worktree', 'add', '-q', '--detach', lane, 'HEAD')
        block = _root_block(lane, impl)
        expect('`<bare parent>/lanes/`' in block and DEFAULT_LANES not in block,
               'a bare-clone block does not name <bare parent>/lanes/ only: %r' % block)
    with _fixture({'.sdlc/config': 'ticket_root: tickets\n'}) as root:
        block = _root_block(root, impl)
        expect('`.sdlc/tickets/` holds SDLC tickets' in block,
               'a ticket_root: tickets block does not name .sdlc/tickets/: %r' % block)
    with _fixture() as root:
        block = _root_block(root, impl)
        expect('.sdlc' not in block and 'SDLC tickets are not set up here: the repository has no SDLC settings.' in block,
               'a repo with no .sdlc/ folder gets .sdlc/ lines: %r' % block)
        expect('`%s`' % _lane_root(root) in block, 'a repo with no .sdlc/ folder lost the wtroot.root() lane line')


def _ticket_root_never(root):
    """Defect variant: .sdlc/config is always left alone."""
    return ticket_root_change(root)._replace(new=None, label='present')


def _ticket_root_always(root):
    """Defect variant: the line is appended whatever the repo already holds."""
    c = ticket_root_change(root)
    old = c.old or ''
    return c._replace(new=old + ('' if not old or old.endswith('\n') else '\n') + ONBOARD_CONFIG_LINE + '\n')


def _ticket_root_old_default(root):
    """Defect variant: a new repo gets the T-0814 line, so its tickets land in .sdlc/tickets/."""
    c = ticket_root_change(root)
    return c._replace(new='ticket_root: tickets\n') if _changed(c) else c


def _tickets_new(root):
    """Run the sibling tickets.py `--root .sdlc new chore x "x"` in root; (rc, stdout, stderr)."""
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tickets.py')
    p = subprocess.run([sys.executable, script, '--root', '.sdlc', 'new', 'chore', 'x', 'x'], cwd=root,
                       capture_output=True, text=True)
    return p.returncode, p.stdout.strip(), p.stderr.strip()


def gate_ticket_root(impl):
    """T-0857, T-1337: setup --init adds the settings block with `work_root: docs/tickets` to AGENTS.md in a new repo with no settings,
    and makes no .sdlc/config (--dry-run shows it in the diff and writes nothing; without --init stderr lists it), the root block names
    docs/tickets/, and tickets.py new then files under docs/tickets/. An existing .sdlc/config (with or without
    a work_root line) and a repo with a ticket folder or a refs/sdlc/ids/ ref are never changed."""
    config = '.sdlc/config'
    line = ONBOARD_CONFIG_LINE

    def first(root, want=line):
        """True when AGENTS.md holds the settings block with this line, once, and there is no .sdlc/config."""
        return _text(root, 'AGENTS.md').count(FIRST_SETTINGS.replace(line, want)) == 1 and not _exists(root, config)
    with _fixture(V2_LAYOUT) as root:
        rc, out, err = _call(run_setup, root, impl, dry_run=True, init=True)
        expect(rc == 0 and '+++ b/AGENTS.md' in out.splitlines() and '+' + line in out.splitlines() and config not in out.split(),
               'new repo: --dry-run --init diff lacks the settings: %r' % out)
        expect(not os.path.exists(os.path.join(root, '.sdlc')), 'new repo: --dry-run wrote .sdlc/')
        rc, out, err = _call(run_setup, root, impl, dry_run=True)
        expect('--init would set %s in AGENTS.md' % line in err.splitlines(),
               'new repo: setup without --init does not list the settings: %r' % err)
        rc, out, err = _call(run_setup, root, impl, init=True)
        expect(rc == 0 and first(root), 'new repo: --init did not add the settings block with %r: %r %r' % (line, out, err))
        expect('`docs/tickets/` holds SDLC tickets' in _text(root, 'AGENTS.md'),
               'new repo: the root block does not name docs/tickets/')
        rc, out, err = _tickets_new(root)
        expect(rc == 0 and out.replace(os.sep, '/').endswith('docs/tickets/x/handoff.md')
               and os.path.isfile(os.path.join(root, 'docs', 'tickets', 'x', 'handoff.md'))
               and first(root),
               'new repo: tickets.py new after --init did not file under docs/tickets/: rc=%d %r %r' % (rc, out, err))
        expect('- `tickets/`' in _text(root, LAYOUT_PATH) and '`work/`' not in _text(root, LAYOUT_PATH)
               and '| `tickets/` | Ticket and task folders' in _text(root, 'docs/' + CONTRACT),
               'new repo: docs/layout.md and docs/CONTEXT.md do not name tickets/ as the work home')
        script = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'docs_check.py')
        p = subprocess.run([sys.executable, script, '--root', root], capture_output=True, text=True)
        expect(p.returncode == 0 and ' 0 errors' in p.stdout + p.stderr,
               'new repo: docs_check reports errors after a ticket: %r' % (p.stdout + p.stderr))
    with _fixture({config: 'work_root: docs/records\n', LAYOUT_PATH: LAYOUT_TEMPLATE}) as root:
        rc, out, err = _call(run_setup, root, impl, init=True)
        docs = _text(root, 'docs/' + CONTRACT) if rc == 0 else ''
        expect(rc == 0 and '| `work/` | Ticket and task folders' in docs
               and '`records/`' not in docs and _text(root, LAYOUT_PATH) == LAYOUT_TEMPLATE,
               'work_root: docs/records with a kept layout: docs/CONTEXT.md does not follow the layout work/ home')
    # T-0980: a layout with the work/ home and no config; typed, so the .sdlc/ set has no forwarder (T-0996)
    with _fixture({LAYOUT_PATH: LAYOUT_TEMPLATE}) as root:
        rc, out, err = _call(run_setup, root, impl, init=True)
        expect(rc == 0 and first(root, KEPT_CONFIG_LINE)
               and _text(root, LAYOUT_PATH) == LAYOUT_TEMPLATE,
               'own layout, no config: --init did not set %s and keep the layout: %r %r'
               % (KEPT_CONFIG_LINE, out, err))
        rc, out, err = _tickets_new(root)
        expect(rc == 0 and os.path.isfile(os.path.join(root, 'docs', 'work', 'x', 'handoff.md')),
               'own layout, no config: tickets.py new did not file under docs/work/: rc=%d %r %r' % (rc, out, err))
        script = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'docs_check.py')
        p = subprocess.run([sys.executable, script, '--root', root], capture_output=True, text=True)
        expect(p.returncode == 0 and ' 0 errors' in p.stdout + p.stderr,
               'own layout, no config: docs_check reports errors after a ticket: %r' % (p.stdout + p.stderr))
    with _fixture({LAYOUT_PATH: _rename_work_home(LAYOUT_TEMPLATE, 'docs/tickets/')}) as root:
        rc, out, err = _call(run_setup, root, impl, init=True)  # a layout that already names tickets/ keeps it
        expect(rc == 0 and first(root),
               'own layout with a tickets/ home: --init did not set %s: %r %r' % (line, out, err))
    for label, files in (('config without work_root', {config: 'claim_days: 9'}),
                         ('config with work_root', {config: 'work_root: docs/work\n'}),
                         ('empty config', {config: ''}),
                         ('flat ticket', {'.sdlc/alpha/handoff.md': '---\nid: T-0001\nstatus: ready\n---\n'}),
                         ('layout: flat', {config: 'layout: flat\n'}),
                         ('ticket_root', {config: 'ticket_root: tickets\n'}), ('id ref', {})):
        with _fixture(files) as root:
            if label == 'id ref':
                _git(root, '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-q', '--allow-empty', '-m', 'x')
                _git(root, 'update-ref', 'refs/sdlc/ids/T-0001', 'HEAD')
            before = _text(root, config) if os.path.isfile(os.path.join(root, '.sdlc', 'config')) else None
            rc, out, err = _call(run_setup, root, impl, init=True)
            after = _text(root, config) if os.path.isfile(os.path.join(root, '.sdlc', 'config')) else None
            expect(rc == 0 and after == before and config not in out, '%s: --init changed %s: %r -> %r'
                   % (label, config, before, after))


def gate_legacy_hint(impl):
    """check prints LEGACY_HINT once on stderr in an undeclared repo and none in a declared one, with exit 0 in both;
    the command the hint names runs (rc 0) and writes nothing (T-0921, design Upgrade path step 2)."""
    for label, seed, want in (('undeclared', V1_LAYOUT, 1), ('declared', {}, 0)):
        with _fixture(seed) as root:
            rc, out, err = _call(run_setup, root, impl, init=True)
            expect(rc == 0, '%s: setup exited %d: %s' % (label, rc, err.strip()))
            _git(root, 'add', '-A')
            rc, out, err = _call(run_check, root, impl)
            expect(rc == 0, '%s: check exited %d: %s %s' % (label, rc, out.strip(), err.strip()))
            got = err.splitlines().count(LEGACY_HINT)
            expect(got == want, '%s: check printed the legacy hint %d times, expected %d: %r' % (label, got, want, err))
            if want:
                cmd = LEGACY_HINT.split(': ', 1)[1].split(' shows ', 1)[0].split()
                expect(cmd[0] == 'onboard.py', 'the hint names %r, not onboard.py' % cmd[0])
                before = _snapshot(root)
                p = subprocess.run([sys.executable, os.path.abspath(__file__)] + cmd[1:], cwd=root,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
                expect(p.returncode == 0 and 'move docs:' in p.stdout,
                       'the hint command %s exited %d: %s %s' % (' '.join(cmd), p.returncode, p.stdout, p.stderr))
                expect(_snapshot(root) == before, 'the hint command wrote files')


# Fixture for migrate-context: a 1.0.21 repo (v1 set, undeclared) with a hand-written line, an sdlc-lite block, a
# CLAUDE.md holding other text, a frozen reports home, a report evidence folder and a work record folder, each with
# its own pair, and referrers of a folder entry inside and outside the write-once set.
MIGRATE_HAND = 'Hand-written: keep this line.\n'
FOREIGN_BLOCK = ('<!-- sdlc-lite:managed:start v1 sha256:463978a49a07 -->\n## Contents\n\n- [o1.md](o1.md)\n'
                 '<!-- sdlc-lite:managed:end -->\n')
FOREIGN_STUB = '<!-- sdlc-lite:managed:start v1 sha256:336cc4fbf19b -->\n@AGENTS.md\n<!-- sdlc-lite:managed:end -->\n'
GUIDE_NOTE = 'Guide notes for Claude.\n'
REPORT_TEXT = '# reports\n\nDated evidence; no per-file list.\n'
TOPIC_REF = 'See [the topic](specs/topic/AGENTS.md).\n'
MIGRATE_DOCS = dict(V1_LAYOUT, **{
    'docs/README.md': '# Docs\n',
    'docs/loose.md': TOPIC_REF,
    'docs/specs/a.md': '# A\n',
    'docs/specs/b.md': '# B\n',
    'docs/specs/topic/x.md': '# X\n',
    'docs/specs/topic/y.md': '# Y\n',
    'docs/specs/topic/AGENTS.md': '# topic\n\n' + MIGRATE_HAND,
    'docs/guides/README.md': '# Guides\n',
    'docs/guides/g1.md': '# G1\n',
    'docs/guides/g2.md': '# G2\n',
    'docs/guides/CLAUDE.md': GUIDE_NOTE + STUB,
    'docs/other/o1.md': '# O1\n',
    'docs/other/o2.md': '# O2\n',
    'docs/other/AGENTS.md': '# other\n\n' + MIGRATE_HAND + '\n' + FOREIGN_BLOCK,
    'docs/other/CLAUDE.md': FOREIGN_STUB,
    'docs/reports/2026-01-01-a.md': '# A\n',
    'docs/reports/2026-01-02-b.md': 'Cites docs/specs/topic/AGENTS.md.\n',
    'docs/reports/AGENTS.md': REPORT_TEXT,
    'docs/reports/CLAUDE.md': STUB,
    'docs/reports/2026-01-01-a/AGENTS.md': '# evidence\n',
    'docs/reports/2026-01-01-a/CLAUDE.md': STUB,
    'docs/reports/2026-01-01-a/e1.md': '# E1\n',
    'docs/work/0001-demo/handoff.md': '# Handoff\n',
    'docs/work/0001-demo/AGENTS.md': '# record\n',
    'docs/work/0001-demo/CLAUDE.md': STUB,
})
MIGRATED = ('docs', 'docs/specs', 'docs/specs/topic', 'docs/guides', 'docs/other')
KEPT_PAIRS = ('docs/reports/2026-01-01-a', 'docs/work/0001-demo')


@contextlib.contextmanager
def _copy_of(base):
    """A throwaway copy of the fixture work tree at base, its .git included."""
    tmp = tempfile.mkdtemp(prefix='onboard-migrate-')
    try:
        root = os.path.join(tmp, 'demo')
        shutil.copytree(base, root, symlinks=True)
        yield root
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _is_declared(root):
    return declared(parse_layout(os.path.join(root, 'docs', 'layout.md')))


def _is_typed(root):
    return parse_layout(os.path.join(root, 'docs', 'layout.md')).typed


def _expect_check_clean(root, what):
    _git(root, 'add', '-A')
    rc, out, err = _call(run_check, root, REAL)
    expect(rc == 0, '%s: check exited %d: %s %s' % (what, rc, out.strip(), err.strip()))
    expect(LEGACY_HINT not in err, '%s: check still prints the legacy hint' % what)
    expect(_is_declared(root), '%s: docs/layout.md is not declared' % what)
    expect(_is_typed(root), '%s: docs/layout.md does not declare the typed folder files' % what)
    found = find_block(_text(root, 'AGENTS.md'))
    expect(found.status == 'block' and found.block.version == TYPED_VERSION
           and ROOT_CONTRACT_LINE in found.block.text, '%s: the root block is not the typed set' % what)


def _mcall(run, root, **kw):
    out, err = io.StringIO(), io.StringIO()
    rc = run(root, out=out, err=err, **kw)
    return rc, out.getvalue(), err.getvalue()


def _exists(root, path):
    return os.path.isfile(os.path.join(root, *path.split('/')))


def gate_migrate_context(run):
    """migrate-context per design Upgrade path steps 3 to 6 (T-0921): the dry run writes nothing; --apply copies,
    verifies and removes per folder, keeps a hand-written line, an sdlc-lite block and a CLAUDE.md's other text, never
    touches a report evidence folder or a work record, rewrites referrers outside the write-once set, then declares the
    layout and refreshes the root block to v2, check-clean; --path migrates a frozen home; a tampered copy stops with
    both files kept and the layout undeclared; a run stopped after docs/ is removed and before the declaration, or
    right after a copy, resumes to the declared, check-clean state; a case-folded collision refuses before any write."""
    with _fixture(MIGRATE_DOCS) as base:
        _git(base, 'add', '-A')
        rc, out, err = _call(run_setup, base, REAL, init=True)
        expect(rc == 0, 'migrate fixture: setup exited %d: %s' % (rc, err.strip()))
        _git(base, 'add', '-A')
        rc, out, err = _call(run_check, base, REAL)
        expect(rc == 0 and err.splitlines().count(LEGACY_HINT) == 1,
               'migrate fixture: check before the move exited %d or lacks the hint: %s %s' % (rc, out, err))
        # Step 3: the dry run prints the plan and writes nothing.
        with _copy_of(base) as root:
            before = _snapshot(root)
            rc, out, err = _mcall(run, root)
            expect(rc == 0, 'dry run exited %d: %s' % (rc, err.strip()))
            expect(_snapshot(root) == before, 'the dry run wrote files')
            for want in ('move docs/specs/topic: docs/specs/topic/AGENTS.md', '-> docs/specs/topic/CONTEXT.md',
                         MIN_VERSION_LINE, 'referrer docs/loose.md (1): listed',
                         'referrer docs/reports/2026-01-02-b.md (1): write-once', 'skip docs/work/0001-demo: work record',
                         'skip docs/reports/2026-01-01-a: report evidence', 'skip docs/reports: frozen path'):
                expect(want in out, 'the dry run does not print %r: %s' % (want, out))
            expect('minimum: every host working this repository runs an sdlc plugin newer than 1.6.3 ' in out,
                   'the dry run minimum line does not name 1.6.3: %s' % out)
        # Step 4: --apply with --rewrite-refs.
        with _copy_of(base) as root:
            kept = {p: _text(root, p) for p in ['docs/reports/AGENTS.md', 'docs/reports/CLAUDE.md',
                                                'docs/reports/2026-01-02-b.md']
                    + ['%s/%s' % (f, n) for f in KEPT_PAIRS for n in ('AGENTS.md', 'CLAUDE.md')]}
            rc, out, err = _mcall(run, root, apply=True, rewrite_refs=True)
            expect(rc == 0, 'apply exited %d: %s %s' % (rc, out.strip(), err.strip()))
            for f in MIGRATED:
                expect(_exists(root, f + '/' + CONTRACT) and not _exists(root, f + '/AGENTS.md'),
                       'apply: %s holds no CONTEXT.md, or still its AGENTS.md' % f)
            for f in ('docs', 'docs/specs', 'docs/specs/topic', 'docs/other'):
                expect(not _exists(root, f + '/CLAUDE.md'), 'apply: the stub %s/CLAUDE.md is kept' % f)
            expect(_exists(root, 'docs/guides/CLAUDE.md') and _text(root, 'docs/guides/CLAUDE.md') == GUIDE_NOTE,
                   'apply: docs/guides/CLAUDE.md lost its other text or kept its import')
            topic = _text(root, 'docs/specs/topic/' + CONTRACT)
            expect(topic.startswith('# topic\n\n' + MIGRATE_HAND), 'apply: the hand-written line did not survive: %r' % topic)
            other = _text(root, 'docs/other/' + CONTRACT)
            expect(other.startswith('# other\n\n' + MIGRATE_HAND + '\n' + FOREIGN_BLOCK),
                   'apply: the sdlc-lite block or its hand line did not survive: %r' % other)
            _, block, _ = _parts(_text(root, 'docs/' + CONTRACT), 'docs')
            _expect_hash(block, 'docs/' + CONTRACT, TYPED_VERSION)
            for f in ('docs', 'docs/specs/topic', 'docs/other'):  # T-0996: each Contents block moved to INDEX.md
                _, block, _ = _parts(_text(root, f + '/' + TYPED_INDEX), f)
                _expect_hash(block, f + '/' + TYPED_INDEX, TYPED_VERSION)
            for p, text in kept.items():
                expect(_exists(root, p) and _text(root, p) == text, 'apply: touched %s' % p)
            expect(_text(root, 'docs/loose.md') == TOPIC_REF.replace('AGENTS.md', CONTRACT),
                   'apply --rewrite-refs: docs/loose.md is %r' % _text(root, 'docs/loose.md'))
            _expect_check_clean(root, 'apply')
            # Step 5: --path migrates the frozen home's contract and nothing below it; the refresh relinks docs/.
            rc, out, err = _mcall(run, root, apply=True, paths=('docs/reports/AGENTS.md',))
            expect(rc == 0, 'apply --path exited %d: %s %s' % (rc, out.strip(), err.strip()))
            expect(_exists(root, 'docs/reports/' + CONTRACT) and _text(root, 'docs/reports/' + CONTRACT) == REPORT_TEXT
                   and not _exists(root, 'docs/reports/AGENTS.md') and not _exists(root, 'docs/reports/CLAUDE.md'),
                   'apply --path: docs/reports did not move verbatim')
            for p in ('docs/reports/2026-01-01-a/AGENTS.md', 'docs/reports/2026-01-01-a/CLAUDE.md'):
                expect(_exists(root, p), 'apply --path: removed %s' % p)
            expect('(reports/%s)' % CONTRACT in _text(root, 'docs/' + TYPED_INDEX), 'apply --path: docs/ not relinked')
            _expect_check_clean(root, 'apply --path')
        # Verify: a tampered copy stops with both files kept, the stub kept, and the layout undeclared.
        tampers = (('a changed carried byte', 'docs/specs/topic', lambda t: t.replace('keep this', 'keep that')),
                   ('a dropped child link', 'docs/specs', lambda t: t.replace('- [topic/](topic/CONTEXT.md)\n', '')))
        for label, folder, change in tampers:
            with _copy_of(base) as root:
                rc, out, err = _mcall(run, root, apply=True,
                                     tamper=lambda f, t, folder=folder, change=change: change(t) if f == folder else t)
                expect(rc == 1, 'tamper (%s): apply exited %d, not 1' % (label, rc))
                for p in (folder + '/AGENTS.md', folder + '/' + CONTRACT, folder + '/CLAUDE.md'):
                    expect(_exists(root, p), 'tamper (%s): %s is gone' % (label, p))
                expect(not _is_declared(root), 'tamper (%s): docs/layout.md was declared' % label)
        # Resume: stopped after docs/ is removed and before the declaration (T-0920's finding), or right after a copy.
        for step, folder in (('removed', 'docs'), ('copied', 'docs/specs/topic')):
            with _copy_of(base) as root:
                def stop(s, f, step=step, folder=folder):
                    if (s, f) == (step, folder):
                        raise MigrateStop(s)
                try:
                    _mcall(run, root, apply=True, hook=stop)
                    expect(False, 'stop after %s %s: the run did not reach the hook' % (step, folder))
                except MigrateStop:
                    pass
                expect(not _is_declared(root), 'stop after %s %s: declared too early' % (step, folder))
                if step == 'removed':
                    _git(root, 'add', '-A')
                    rc, out, err = _call(run_check, root, REAL)
                    expect(rc == 1 and 'broken-link AGENTS.md: docs/AGENTS.md' in out,
                           'stopped run: check exited %d without the broken root link: %s' % (rc, out))
                rc, out, err = _mcall(run, root, apply=True)
                expect(rc == 0, 'rerun after %s %s exited %d: %s %s' % (step, folder, rc, out.strip(), err.strip()))
                for f in MIGRATED:
                    expect(not _exists(root, f + '/AGENTS.md'), 'rerun after %s %s: %s/AGENTS.md left' % (step, folder, f))
                _expect_check_clean(root, 'rerun after %s %s' % (step, folder))
        # Step 3: a case-folded collision refuses before any write.
        with _copy_of(base) as root:
            _put(root, 'docs/guides/context.md', '# lower\n')
            before = _snapshot(root)
            rc, out, err = _mcall(run, root, apply=True)
            expect(rc == 1 and 'case-folds to CONTEXT.md' in err, 'collision: apply exited %d: %s' % (rc, err))
            expect(_snapshot(root) == before, 'collision: apply wrote files')


@contextlib.contextmanager
def _migrate_base():
    """The migrate fixture after setup --init: an undeclared 1.0.21 repo with a v1 root block."""
    with _fixture(MIGRATE_DOCS) as base:
        _git(base, 'add', '-A')
        rc, out, err = _call(run_setup, base, REAL, init=True)
        expect(rc == 0, 'migrate fixture: setup exited %d: %s' % (rc, err.strip()))
        _git(base, 'add', '-A')
        yield base


def gate_migrate_edited_root(run):
    """T-0931 case 1: a root AGENTS.md whose managed block was edited by hand and links docs/AGENTS.md makes the dry
    run and --apply refuse before anything is written (exit 1, the block named, both files kept, undeclared)."""
    with _migrate_base() as root:
        text = _text(root, 'AGENTS.md')
        found = find_block(text)
        expect(found.status == 'block' and 'docs/AGENTS.md' in found.block.text,
               'edited root fixture: the root block does not link docs/AGENTS.md')
        lines = _split_keep(text)
        lines.insert(found.block.end, 'A hand edit inside the block.\n')
        _put(root, 'AGENTS.md', ''.join(lines))
        before = _snapshot(root)
        for apply in (False, True):
            rc, out, err = _mcall(run, root, apply=apply)
            expect(rc == 1 and 'refuse AGENTS.md: the managed block was edited by hand' in err
                   and 'docs/AGENTS.md' in err,
                   'edited root (apply=%s): exited %d without the refusal: %s' % (apply, rc, err.strip()))
            expect(_snapshot(root) == before, 'edited root (apply=%s): wrote files' % apply)
        expect(_exists(root, 'docs/AGENTS.md') and not _is_declared(root), 'edited root: removed or declared')


def gate_migrate_claude_link(run):
    """T-0931 case 2: a CLAUDE.md that is a symbolic link to its folder's AGENTS.md is listed in the plan and removed
    with the pair, so --apply leaves no dangling link and the repo checks clean."""
    with _migrate_base() as base:
        os.remove(os.path.join(base, 'docs', 'specs', 'CLAUDE.md'))
        os.symlink('AGENTS.md', os.path.join(base, 'docs', 'specs', 'CLAUDE.md'))
        _git(base, 'add', '-A')
        with _copy_of(base) as root:
            rc, out, err = _mcall(run, root)
            expect(rc == 0 and 'docs/specs/CLAUDE.md (symbolic link to AGENTS.md: removed)' in out,
                   'claude link: the dry run exited %d or does not list the link: %s %s' % (rc, out, err))
            rc, out, err = _mcall(run, root, apply=True)
            expect(rc == 0, 'claude link: apply exited %d: %s %s' % (rc, out.strip(), err.strip()))
            link = os.path.join(root, 'docs', 'specs', 'CLAUDE.md')
            expect(not os.path.lexists(link) and 'removed docs/specs/CLAUDE.md' in out,
                   'claude link: docs/specs/CLAUDE.md is left (dangling: %s)' % os.path.islink(link))
            _expect_check_clean(root, 'claude link')


def gate_migrate_kept_report(run):
    """T-0931 case 3: --apply reports a CLAUDE.md it keeps for its other text on stderr (design Upgrade path step 4)."""
    with _migrate_base() as root:
        rc, out, err = _mcall(run, root, apply=True)
        expect(rc == 0, 'kept report: apply exited %d: %s %s' % (rc, out.strip(), err.strip()))
        expect(_text(root, 'docs/guides/CLAUDE.md') == GUIDE_NOTE, 'kept report: docs/guides/CLAUDE.md lost its text')
        want = (KEPT_TEXT % 'docs/guides/CLAUDE.md').rstrip('\n')
        expect(want in err.splitlines(), 'kept report: stderr lacks %r: %s' % (want, err))


TYPED_MIGRATE_DOCS = {
    'docs/layout.md': '## Homes\n\n- `reports/`\n\n## Frozen paths\n\n## Folder contracts\n\n- CONTEXT.md\n',
    'docs/specs/a.md': '# A\n',
    'docs/specs/b.md': '# B\n',
    'docs/old/x.md': '# X\n',
    'docs/old/y.md': '# Y\n',
    'docs/reports/2026-01-01-a.md': '# A\n',
    'docs/reports/2026-01-01-a/AGENTS.md': '# evidence\n',
    'docs/reports/2026-01-01-a/CLAUDE.md': STUB,
    'docs/reports/2026-01-01-a/e1.md': '# E1\n',
    '.sdlc/config': 'work_root: docs/work\n',
}
SDLC_HAND = '## Hand notes\n\nHand line kept.\n\n'
SDLC_KNOWN = '## Other records\n\nRead `../docs/old/%s` first.\n\n'  # T-0930 carried it; the reference was renamed since
EVIDENCE = 'docs/reports/2026-01-01-a'


@contextlib.contextmanager
def _typed_base(agents_hand, context_hand=''):
    """A v2 repo (declared, not typed) after setup --init and tickets.py roadmap: .sdlc/AGENTS.md forwarder plus stub,
    the mailbox forwarder pair, docs/ CONTEXT.md files with Contents blocks, a report evidence pair. agents_hand goes
    above the .sdlc/AGENTS.md block, context_hand above the .sdlc/CONTEXT.md text."""
    with _fixture(TYPED_MIGRATE_DOCS) as base:
        _git(base, 'add', '-A')
        rc, out, err = _call(run_setup, base, REAL, init=True)
        expect(rc == 0, 'typed migrate fixture: setup exited %d: %s' % (rc, err.strip()))
        r = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tickets.py'),
                            '--root', '.sdlc', 'roadmap'], cwd=base, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        expect(r.returncode == 0, 'typed migrate fixture: roadmap exited %d: %s' % (r.returncode, r.stderr))
        for p in ('.sdlc/AGENTS.md', '.sdlc/CLAUDE.md', '.sdlc/messages/AGENTS.md', '.sdlc/messages/CLAUDE.md'):
            expect(_exists(base, p), 'typed migrate fixture: %s is missing' % p)
        _put(base, '.sdlc/AGENTS.md', agents_hand + _text(base, '.sdlc/AGENTS.md'))
        _put(base, '.sdlc/CONTEXT.md', context_hand + _text(base, '.sdlc/CONTEXT.md'))
        _git(base, 'add', '-A')
        yield base


def _diff_check(root):
    """(exit status, output) of git diff --cached --check over the whole staged tree (T-1003)."""
    _git(root, 'add', '-A')
    r = subprocess.run(['git', '-C', root, 'diff', '--cached', '--check'], stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, universal_newlines=True)
    return r.returncode, r.stdout


def _pairs_left(root):
    """Every AGENTS.md or CLAUDE.md under .sdlc/ (runtime/ excluded) and docs/, on disk."""
    found = []
    for top in ('.sdlc', 'docs'):
        for folder, dirs, names in os.walk(os.path.join(root, top)):
            rel = os.path.relpath(folder, root).replace(os.sep, '/')
            dirs[:] = [d for d in dirs if rel + '/' + d != '.sdlc/runtime']
            found.extend(rel + '/' + n for n in names if n in ('AGENTS.md', 'CLAUDE.md'))
    return sorted(found)


def gate_migrate_typed(run):
    """T-0996, design Typed folder files, Migration: a v2 repo moves to the typed set in one --apply. The .sdlc/
    forwarder's hand text is carried once above the router block, a text already carried (with an AGENTS.md
    reference renamed since) is not carried again, the mailbox pairs go, each Contents block moves to INDEX.md, the
    layout is typed and check is clean, and a rerun is a no-op. The dry run names .sdlc/AGENTS.md and writes nothing.
    A tampered carry stops with both files kept and the layout not typed. A report evidence pair stays without --path
    and moves with it."""
    with _typed_base(SDLC_HAND) as base:
        with _copy_of(base) as root:
            before = _snapshot(root)
            rc, out, err = _mcall(run, root)
            expect(rc == 0 and _snapshot(root) == before, 'typed dry run exited %d or wrote files: %s' % (rc, err))
            for want in ('move .sdlc: .sdlc/AGENTS.md', MIN_VERSION_LINE, 'skip %s: report evidence folder' % EVIDENCE,
                         'index docs/specs: ', 'remove .sdlc/messages: .sdlc/messages/AGENTS.md'):
                expect(want in out, 'typed dry run does not print %r: %s' % (want, out))
            # T-1003: the skipped evidence pair is named with the command that moves it; the printed command works.
            named = re.findall(r'^skip %s: .*onboard\.py migrate-context --apply --path (\S+)$' % re.escape(EVIDENCE),
                               out, re.M)
            expect(named == [EVIDENCE], 'typed dry run: the skipped evidence pair is not named with its --path command: %s'
                   % out)
            rc, out, err = _mcall(run, root, apply=True)
            expect(rc == 0, 'typed apply before the named command exited %d: %s' % (rc, err))
            rc, out, err = _mcall(run, root, apply=True, paths=tuple(named))
            expect(rc == 0 and not _pairs_left(root),
                   'typed apply with the named --path: the evidence pair stays (rc %d): %s %s' % (rc, _pairs_left(root), err))
        with _copy_of(base) as root:
            rc, out, err = _mcall(run, root, apply=True)
            expect(rc == 0, 'typed apply exited %d: %s %s' % (rc, out.strip(), err.strip()))
            left = _pairs_left(root)
            expect(left == [EVIDENCE + '/AGENTS.md', EVIDENCE + '/CLAUDE.md'],
                   'typed apply: pairs left below the root: %s' % left)
            ctx = _text(root, '.sdlc/' + CONTRACT)
            expect(ctx.count('Hand line kept.') == 1 and ctx.index('Hand line kept.') < ctx.index(START_PREFIX),
                   'typed apply: the .sdlc/AGENTS.md hand text is not above the router block once: %r' % ctx[:200])
            for p in ('.sdlc/INSTRUCTIONS.md', 'docs/specs/' + TYPED_INDEX, 'docs/' + TYPED_INDEX, 'docs/CONTRIBUTING.md'):
                expect(_exists(root, p), 'typed apply: %s is missing' % p)
            expect(START_PREFIX not in _text(root, 'docs/specs/' + CONTRACT),
                   'typed apply: docs/specs/CONTEXT.md keeps a managed block')
            _expect_check_clean(root, 'typed apply')
            rc, out = _diff_check(root)  # T-1003: a moved Contents block leaves no blank line at the end of a file
            expect(rc == 0, 'typed apply: git diff --check fails: %s' % out.strip())
            before = _snapshot(root)
            rc, out, err = _mcall(run, root, apply=True)
            expect(rc == 0 and _snapshot(root) == before, 'typed rerun exited %d or wrote files: %s' % (rc, out))
            rc, out, err = _mcall(run, root, apply=True, paths=(EVIDENCE + '/AGENTS.md',))
            moved = _exists(root, EVIDENCE + '/' + CONTRACT) and _text(root, EVIDENCE + '/' + CONTRACT) == '# evidence\n'
            expect(rc == 0 and moved and not _pairs_left(root),
                   'typed apply --path: the evidence pair did not move (rc %d): %s %s' % (rc, _pairs_left(root), err))
        with _copy_of(base) as root:
            rc, out, err = _mcall(run, root, apply=True, tamper=lambda key, text: text.replace(
                'Hand line kept.', 'Hand line lost.') if key == 'carry:.sdlc' else text)
            expect(rc == 1, 'tampered carry: apply exited %d, not 1' % rc)
            for p in ('.sdlc/AGENTS.md', '.sdlc/CLAUDE.md', '.sdlc/' + CONTRACT):
                expect(_exists(root, p), 'tampered carry: %s is gone' % p)
            expect(not _is_typed(root), 'tampered carry: docs/layout.md declares the typed files')
    with _typed_base(SDLC_KNOWN % 'AGENTS.md', SDLC_KNOWN % CONTRACT) as root:
        rc, out, err = _mcall(run, root, apply=True)
        ctx = _text(root, '.sdlc/' + CONTRACT)
        expect(rc == 0 and ctx.count('## Other records') == 1 and not _exists(root, '.sdlc/AGENTS.md'),
               'carried before: apply exited %d or carried the text again: %r' % (rc, ctx[:300]))


def gate_migrate_topics(run):
    """T-1009: a v1 `layout: topics` repo keeps its .sdlc/work and .sdlc/notes AGENTS.md + CLAUDE.md pairs after
    migrate-context unless SDLC_PAIRS lists them. After --apply no pair is left below .sdlc/ or docs/ except the
    report evidence pair, and onboard.py check, docs_check.py and tickets.py check exit 0."""
    files = {k: v for k, v in TYPED_MIGRATE_DOCS.items() if not k.startswith('docs/old/')}  # docs/old is no home
    files['.sdlc/config'] = 'ticket_root: tickets\nlayout: topics\n'
    with _fixture(files) as base:
        _git(base, 'add', '-A')
        rc, out, err = _call(run_setup, base, REAL, init=True)
        expect(rc == 0, 'topics fixture: setup exited %d: %s' % (rc, err.strip()))
        r = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tickets.py'),
                            '--root', '.sdlc', 'roadmap'], cwd=base, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           universal_newlines=True)
        expect(r.returncode == 0, 'topics fixture: roadmap exited %d: %s' % (r.returncode, r.stderr))
        for folder in ('.sdlc/work', '.sdlc/notes'):
            expect(_exists(base, folder + '/' + CONTRACT), 'topics fixture: %s/%s is missing' % (folder, CONTRACT))
            _put(base, folder + '/AGENTS.md', '# %s\n' % folder)
            _put(base, folder + '/CLAUDE.md', STUB)
        _git(base, 'add', '-A')
        with _copy_of(base) as root:
            rc, out, err = _mcall(run, root, apply=True, paths=(EVIDENCE,))
            expect(rc == 0, 'topics apply exited %d: %s %s' % (rc, out.strip(), err.strip()))
            left = _pairs_left(root)
            expect(not left, 'topics apply: pairs left: %s' % left)
            _expect_check_clean(root, 'topics apply')
            here = os.path.dirname(os.path.abspath(__file__))
            r = subprocess.run([sys.executable, os.path.join(here, 'docs_check.py')], cwd=root, stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, universal_newlines=True)
            errors = [line for line in r.stdout.splitlines() if line.startswith('error ')]
            expect(r.returncode == 1 and len(errors) == 1 and errors[0].startswith('error D-19 %s/' % EVIDENCE),
                   'topics apply: the moved evidence folder is not the one D-19 (T-1061): %r' % errors)
            with open(os.path.join(root, 'docs', 'reports', CONTRACT), 'a') as f:
                f.write('\n- [2026-01-01-a/](2026-01-01-a/CONTEXT.md)\n')
            for script, args in (('docs_check.py', ()), ('tickets.py', ('--root', '.sdlc', 'check'))):
                r = subprocess.run([sys.executable, os.path.join(here, script)] + list(args), cwd=root,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
                expect(r.returncode == 0, 'topics apply: %s %s exited %d: %s %s'
                       % (script, ' '.join(args), r.returncode, r.stdout.strip(), r.stderr.strip()))


def gate_migrate_settings(run):
    """T-1337: migrate-context counts the settings block of a repo without .sdlc/config: the dry run lists the hand-written .sdlc/AGENTS.md as
    a carry and says that the .sdlc/ router files are regenerated, and --apply carries the text into .sdlc/CONTEXT.md."""
    with _fixture(MIGRATE_DOCS) as root:
        _put(root, 'AGENTS.md', MINE + '\n' + (_text(root, 'AGENTS.md') if _exists(root, 'AGENTS.md') else ''))
        if _exists(root, SDLC_CONFIG_PATH):
            os.remove(os.path.join(root, *SDLC_CONFIG_PATH.split('/')))
        _git(root, 'add', '-A')
        rc, out, err = _call(run_setup, root, REAL, init=True)
        expect(rc == 0 and not _exists(root, SDLC_CONFIG_PATH), 'migrate settings fixture: setup exited %d: %s' % (rc, err.strip()))
        _put(root, '.sdlc/AGENTS.md', '# By hand\n\nAsk Ada first.\n')
        _git(root, 'add', '-A')
        rc, out, err = _mcall(run, root)
        expect(rc == 0 and 'move .sdlc: .sdlc/AGENTS.md' in out, 'a block: the .sdlc/AGENTS.md is no carry: %d %r %r' % (rc, out, err))
        expect('regenerate .sdlc/: ' in out, 'a block: the dry run does not name the .sdlc/ router files: %r' % out)
        rc, out, err = _mcall(run, root, apply=True)
        expect(rc == 0 and 'Ask Ada first.' in _text(root, '.sdlc/' + CONTRACT) and not _exists(root, '.sdlc/AGENTS.md'),
               'a block: --apply did not carry .sdlc/AGENTS.md: %d %r %r' % (rc, out, err))


def _migrate_config_only(*args, **kw):
    """_migrate as it was before T-1337: only .sdlc/config is a place for settings."""
    real = globals()['settings_file']
    globals()['settings_file'] = lambda root: os.path.isfile(os.path.join(root, *SDLC_CONFIG_PATH.split('/')))
    try:
        return _migrate(*args, **kw)
    finally:
        globals()['settings_file'] = real


REMOVE_USER_TEXT = '# Mine\n\nUser text.\n\n```\n<!-- sdlc:managed:end -->\n```\n'


@contextlib.contextmanager
def _remove_fixture():
    """A repo with user text in AGENTS.md and a user document, plus the files remove never touches (.sdlc/config,
    docs/layout.md, .claude/settings.json, the git-ignored mailbox) already there, so setup --init adds only what
    remove takes out. Yields (root, the tree before setup)."""
    import messages
    with _fixture({'AGENTS.md': REMOVE_USER_TEXT, 'docs/specs/a.md': '# A\n\nUser document.\n',
                   SDLC_CONFIG_PATH: 'work_root: docs/tickets\n',
                   '.claude/settings.json': '{\n  "agent": "sdlc:factory"\n}\n'}) as root:
        _put(root, LAYOUT_PATH, _default_layout(root, REAL))
        messages.write_entries(os.path.join(root, '.sdlc', 'messages'))
        before = _snapshot(root)
        rc, out, err = _call(run_setup, root, REAL, init=True)
        text = _text(root, ROUTES_PATH)
        expect(rc == 0 and START_PREFIX in text and ROUTES_START_PREFIX in text
               and len(_files(root)) > len([k for k, v in before.items() if v is not None]),
               'setup --init added no blocks or files to the remove fixture: %d %r' % (rc, err))
        yield root, before


def gate_remove(remove):
    """T-1062: setup --init then remove --yes restores every file byte for byte (files setup created are gone);
    remove without --yes writes nothing; an unbalanced managed or routes marker is reported and its file left
    byte-identical while the other files are still cleaned."""
    for label, start, marker in (('managed end', START_PREFIX, END_MARKER),
                                 ('routes end', ROUTES_START_PREFIX, ROUTES_END)):
        with _remove_fixture() as (root, _):
            text = _text(root, ROUTES_PATH)
            at = text.index(marker + '\n', text.index(start))  # the user text holds a fenced end marker before it
            broken = text[:at] + text[at + len(marker) + 1:]
            _put(root, ROUTES_PATH, broken)
            rc, out, err = _call(lambda r, i, **kw: remove(r, True, **kw), root, None)
            expect(rc == 1 and 'malformed AGENTS.md: ' in err and _text(root, ROUTES_PATH) == broken
                   and not _exists(root, 'CLAUDE.md'),
                   'unbalanced %s marker: %d %r %r, or AGENTS.md changed, or CLAUDE.md kept' % (label, rc, out, err))
    for label, start in (('managed', START_PREFIX), ('routes', ROUTES_START_PREFIX)):
        with _remove_fixture() as (root, _):
            text = _text(root, ROUTES_PATH)
            at = text.index('\n', text.index(start)) + 1  # the first line inside the block
            edited = text[:at] + 'Hand edit. ' + text[at:]
            _put(root, ROUTES_PATH, edited)
            rc, out, err = _call(lambda r, i, **kw: remove(r, True, **kw), root, None)
            expect(rc == 1 and 'edited AGENTS.md: ' in err and _text(root, ROUTES_PATH) == edited
                   and not _exists(root, 'CLAUDE.md'),
                   'hand-edited %s block without --force: %d %r %r, or AGENTS.md changed' % (label, rc, out, err))
            rc, out, err = _call(lambda r, i, **kw: remove(r, True, force=True, **kw), root, None)
            expect(rc == 0 and _text(root, ROUTES_PATH) == REMOVE_USER_TEXT,
                   'hand-edited %s block with --force was not stripped: %d %r %r' % (label, rc, out, err))
    with _remove_fixture() as (root, before):
        after = _snapshot(root)
        rc, out, err = _call(lambda r, i, **kw: remove(r, False, **kw), root, None)
        expect(rc == 0 and 'would strip AGENTS.md\n' in out and 'would delete CLAUDE.md\n' in out
               and _snapshot(root) == after, 'remove without --yes: %d %r %r, or it wrote' % (rc, out, err))
        rc, out, err = _call(lambda r, i, **kw: remove(r, True, **kw), root, None)
        now = _snapshot(root)
        diff = sorted(k for k in set(before) | set(now) if before.get(k, 0) != now.get(k, 0))
        expect(rc == 0 and 'stripped AGENTS.md\n' in out and now == before,
               'remove --yes did not restore the tree: %d %r %r; differs %s' % (rc, out, err, diff))
        rc, out, err = _call(lambda r, i, **kw: remove(r, True, **kw), root, None)
        expect(rc == 0 and out == '' and _snapshot(root) == before, 'a second remove --yes changed: %r' % out)


MINE = '<!-- sdlc:settings:start -->\n# ours \xe9\n\n  work_root:  docs/mine  # kept \n# plugin_min: 9\n\t\nclaim_days: 3\n<!-- sdlc:settings:end -->\n'


def gate_settings(impl):
    """T-1337: the settings block of the root AGENTS.md is the project's. setup leaves its bytes as they are wherever it stands, also with
    --force; remove keeps it and says so; check warns above 1,500 bytes; a block that cannot be used stops all three before they write."""
    config = '.sdlc/config'
    check = functools.partial(_call, run_check)

    def remove(root, **kw):
        return _call(lambda r, i, **k: run_remove(r, True, **k), root, None, **kw)
    # a new project: once, and then nothing more
    with _fixture() as root:
        rc, out, err = _call(run_setup, root, impl, init=True)
        text = _text(root, 'AGENTS.md')
        expect(rc == 0 and text.count(FIRST_SETTINGS) == 1 and not _exists(root, config), 'new project: %d %r %r' % (rc, text[-900:], err))
        expect(out.splitlines().count('created AGENTS.md') == 1, 'new project: AGENTS.md is made more than once: %r' % out)
        expect(text.index(END_MARKER) < text.index(FIRST_SETTINGS) < text.index(ROUTES_START_PREFIX), 'new project: the order of the blocks: %r' % text)
        snap = _snapshot(root)
        rc, out, err = check(root, impl)
        expect(rc == 0 and 'settings block' not in err, 'new project: check says %d %r %r' % (rc, out, err))
        rc, out, err = _call(run_setup, root, impl, init=True)
        expect(rc == 0 and _snapshot(root) == snap and not out, 'new project: a second --init changed something: %r %r' % (out, err))
    # the same files as with the settings in the file, but for the name of the place
    made = []
    for files in ({config: 'work_root: docs/mine\n'}, {'AGENTS.md': MINE}):
        with _fixture(files) as root:
            rc, out, err = _call(run_setup, root, impl, init=True)
            expect(rc == 0, 'work_root: docs/mine: %d %r' % (rc, err))
            made.append({k: v for k, v in _snapshot(root).items() if v is not None and k not in (config, 'AGENTS.md')})
            _, block, _ = _parts(_text(root, 'AGENTS.md'), 'AGENTS.md')
            expect('`docs/mine/` holds SDLC tickets' in block.text and 'docs/mine/CONTEXT.md' in made[-1], 'the block does not name docs/mine/: %r' % block.text)
    differ = sorted(k for k in {**made[0], **made[1]} if made[0].get(k) != made[1].get(k))
    expect(differ == sorted(p.replace('docs/tickets/', 'docs/mine/') for p in OLD_SDLC_FILES + ['docs/tickets/by-hand.md'])
           and not any(k.startswith('.sdlc/') for k in made[1]), 'the settings block gives other files than .sdlc/config, but for the work records: %r' % differ)
    # a root block of an older template, as T-1337 wrote it, comes up to date (T-1338)
    with _fixture({'AGENTS.md': _region(6, '## Documents\n\nThe `.sdlc/INSTRUCTIONS.md` Folder layout lists it.\n') + '\n' + MINE}) as root:
        rc, out, err = _call(run_setup, root, impl, init=True)
        got = _parts(_text(root, 'AGENTS.md'), 'AGENTS.md')[1]
        expect(rc == 0 and got.version == 7 and 'INSTRUCTIONS.md' not in got.text and 'through the `sdlc:ticket` skill' in got.text,
               'the block of template 6 was not brought up to date: %r' % got.text)
    # byte for byte, wherever it stands, with every other block stale or edited
    old, routes = _region(TEMPLATE_VERSION, 'STALE\n', 'as written\n'), ROUTES_START % (ROUTES_VERSION, digest('- old\n')) + '\n- STALE\n' + ROUTES_END + '\n'
    for nl in ('\n', '\r\n'):
        for order in ((MINE, old, routes), (old, MINE, routes), (old, routes, MINE), (MINE,)):
            text = '# Mine\n\n' + 'text\n'.join(order) + 'the end'
            with _fixture({LAYOUT_PATH: LAYOUT_TEMPLATE}) as root:
                _put(root, 'AGENTS.md', text.replace('\n', nl))
                for force in (False, True):
                    rc, out, err = _call(run_setup, root, impl, init=True, force=force)
                    got = _text(root, 'AGENTS.md')
                    expect(rc == 0 and got.count(MINE.replace('\n', nl)) == 1 and got.count('sdlc:settings:') == 2 and not _exists(root, config),
                           'the settings block changed (force %s, %r): %r %r' % (force, nl, got, err))
                expect('STALE' not in got, '--force did not replace the other blocks: %r' % got)
                rc, out, err = remove(root)
                got = _text(root, 'AGENTS.md')
                expect(rc == 0 and MINE.replace('\n', nl) in got and START_PREFIX not in got and ROUTES_START_PREFIX not in got
                       and "kept AGENTS.md settings block: the settings are the project's" in out, 'remove: %d %r %r %r' % (rc, out, err, got))
    # inside a block that setup replaces and remove strips
    stamped = [ROUTES_START % (ROUTES_VERSION, digest(x)) + '\n' + MINE + ROUTES_END + '\n' for x in (MINE, 'as written\n')]
    for label, inside, edited in (('managed', _region(TEMPLATE_VERSION, MINE), _region(TEMPLATE_VERSION, MINE, 'as written\n')), ('routes', *stamped)):
        with _fixture({LAYOUT_PATH: LAYOUT_TEMPLATE}) as root:
            if label == 'managed':
                _put(root, 'AGENTS.md', edited)
                rc, out, err = _call(run_setup, root, impl)
                expect(edited in _text(root, 'AGENTS.md') and 'move the settings out of it first' in err and '--force' not in err, 'an edited block with the settings inside: %r' % err)
            _put(root, 'AGENTS.md', edited)
            rc, out, err = _call(run_setup, root, impl, init=True, force=True)
            expect(rc == 0 and edited in _text(root, 'AGENTS.md') and 'the settings block is inside the block' in err, '%s block with the settings inside, --force: %r %r' % (label, err, _text(root, 'AGENTS.md')))
            _put(root, 'AGENTS.md', inside)
            rc, out, err = _call(run_setup, root, impl, init=True)
            expect(MINE in _text(root, 'AGENTS.md') and 'the settings block is inside the block' in err, '%s block with the settings inside: setup dropped them: %r' % (label, err))
            _put(root, 'AGENTS.md', inside)
            rc, out, err = remove(root, force=True)
            expect(rc == 1 and _text(root, 'AGENTS.md') == inside and 'the settings block is inside the block' in err, '%s block with the settings inside, remove: %d %r' % (label, rc, err))
    # the size, in bytes between the markers
    for extra, warns in ((0, False), (1, True)):
        body = 'work_root: docs/mine\n# \xe9'
        body += 'x' * (1500 - len(body.encode('utf-8')) - 1 + extra) + '\n'
        with _fixture({'AGENTS.md': '# Mine\n' + 'y' * 2000 + '\n<!-- sdlc:settings:start -->\n' + body + '<!-- sdlc:settings:end -->\n'}) as root:
            _call(run_setup, root, impl, init=True)
            rc, out, err = check(root, impl)
            expect(rc == 0 and ('warning: AGENTS.md: the settings block holds 1501 bytes, over the 1500-byte target' in err) == warns
                   and ('settings block holds' in err) == warns, '%d bytes of settings: %d %r' % (1500 + extra, rc, err))
    # a block that cannot be used, and settings in both places
    for files, says in (({'AGENTS.md': MINE.replace('settings:end', 'x')}, 'AGENTS.md:1: the settings block has only this marker'),
                        ({'AGENTS.md': MINE, config: 'claim_days: 3\n'}, '.sdlc/config:1: `claim_days: 3` is a second place')):
        with _fixture(files) as root:
            snap = _snapshot(root)
            for name, (rc, out, err) in (('setup', _call(run_setup, root, impl, init=True)), ('check', check(root, impl)), ('remove', remove(root))):
                expect(rc == 1 and says in err and err.startswith('onboard.py: ') and _snapshot(root) == snap, '%s: %s: %d %r %r' % (says, name, rc, out, err))
    # setup never writes through a symbolic link
    with _fixture({'CLAUDE.md': '# Mine\n'}) as root:
        os.symlink('CLAUDE.md', os.path.join(root, 'AGENTS.md'))
        rc, out, err = _call(run_setup, root, impl)
        expect('--init would set work_root: docs/tickets in .sdlc/config' in err, 'AGENTS.md is a symbolic link: %r' % err)
        rc, out, err = _call(run_setup, root, impl, init=True)
        expect('sdlc:settings' not in _text(root, 'CLAUDE.md') and (rc or _text(root, config) == 'work_root: docs/tickets\n'),
               'AGENTS.md is a symbolic link: %d %r %r' % (rc, err, _text(root, 'CLAUDE.md')))


MOVE_SETTINGS = 'work_root: docs/work\n# ours\nticket_folders: numbered\nland_gate: make all # quick\n'
MOVE_HAND = '## Ours\n\n- Evals: `../docs/work/evals/`.\n'
MOVE_LEDGER = '{"to": "a", "rc": 0}\n{"to": "b", "rc": 0}\n'
MOVE_IGNORED = {'.sdlc/runtime/tasks/0001-a/runs.jsonl': '{}\n', '.sdlc/runtime/note.md': 'n\n', '.sdlc/messages/receivers.json': '{"receivers": {}}\n'}


def _move_git(root, *args):
    return subprocess.run(('git', '-C', root, '-c', 'user.name=t', '-c', 'user.email=t@example.invalid', '-c', 'commit.gpgsign=false') + args,
                          check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout.decode('utf-8')


def _move_state_of(root):
    """What a run leaves: the files, and what git has of them."""
    return _snapshot(root), _move_git(root, 'ls-files', '-s')


@contextlib.contextmanager
def _move_base():
    """make(kind) gives a new copy of a project: `file`, set up with .sdlc/config, or `block`, the same with its settings in AGENTS.md already
    (T-1337) and the guidance in .sdlc/. Both have hand-written lines, a ledger, files SDLC does not know and ignored ones."""
    with _fixture({SDLC_CONFIG_PATH: MOVE_SETTINGS, '.gitignore': '*.log\n.sdlc/runtime/\n.sdlc/messages/\n__pycache__/\n'}) as first:
        rc, out, err = _call(run_setup, first, REAL, init=True)
        expect(rc == 0 and _exists(first, '.sdlc/INSTRUCTIONS.md') and _exists(first, '.sdlc/messages/CONTEXT.md'), 'move fixture: %d %s' % (rc, err))
        _put(first, '.sdlc/CONTEXT.md', MOVE_HAND + _text(first, '.sdlc/CONTEXT.md'))
        _put(first, '.sdlc/INSTRUCTIONS.md', _text(first, '.sdlc/INSTRUCTIONS.md') + 'Ask Ada first.\n')
        _put(first, '.sdlc/by-hand.md', 'By hand, ours.\n' + _text(first, '.sdlc/by-hand.md'))
        _put(first, roots.OLD_LEDGER, MOVE_LEDGER)
        _put(first, '.sdlc/_templates/feature.md', 'ours\n')
        _git(first, 'add', '-A')
        _git(first, 'add', '-f', '.sdlc/messages/.gitignore', '.sdlc/messages/CONTEXT.md')
        _move_git(first, 'commit', '-q', '-m', 'a')
        for path, text in MOVE_IGNORED.items():
            _put(first, path, text)
        _put(first, '.sdlc/own.txt', 'mine\n')
        count = itertools.count()

        def make(kind='file'):
            root = os.path.join(os.path.dirname(first), 'copy%d' % next(count))
            shutil.copytree(first, root, symlinks=True)
            if kind == 'block':
                _put(root, 'AGENTS.md', _text(root, 'AGENTS.md') + '\n' + settings_block(MOVE_SETTINGS))
                os.remove(os.path.join(root, *SDLC_CONFIG_PATH.split('/')))
                _move_git(root, 'commit', '-q', '-a', '-m', 'b')
            return root
        yield make


def _move(run, root, **kw):
    out, err = io.StringIO(), io.StringIO()
    rc = run(root, out=out, err=err, **kw)
    return rc, out.getvalue(), err.getvalue()


def gate_move_state(run):
    """T-1339: move-state prints every move and writes nothing without --apply; with it each tracked part of .sdlc/ is in its new place, the
    ignored files are as they were and stay ignored, a file SDLC does not know stays and is named, an older version refuses, and a second
    run and one after --finish change nothing."""
    import plugin_min
    with _move_base() as make:
        for kind in ('file', 'block'):
            root = make(kind)
            before = _move_state_of(root)
            rc, out, err = _move(run, root)
            expect(rc == 0 and _move_state_of(root) == before and 'dry run' in err, 'preview, %s: %d %s' % (kind, rc, err))
            moves = ['leave `plugin_min: 1.22.0` as the only line of .sdlc/config', 'move the hand-written lines of .sdlc/CONTEXT.md to docs/work/CONTEXT.md',
                     'move the hand-written lines of .sdlc/INSTRUCTIONS.md to docs/work/CONTEXT.md',
                     'move the hand-written lines of .sdlc/by-hand.md to docs/work/by-hand.md', 'move .sdlc/by-hand.md to docs/work/by-hand.md',
                     'move .sdlc/gate-ledger.jsonl to docs/work/gate-ledger.jsonl', 'remove .sdlc/CONTEXT.md: ', 'remove .sdlc/INSTRUCTIONS.md: ',
                     'remove .sdlc/messages/.gitignore: ', 'remove .sdlc/messages/CONTEXT.md: ', 'write /.sdlc/ to .gitignore', 'refresh the blocks of AGENTS.md']
            moves += ['move the settings of .sdlc/config to the settings block of AGENTS.md'] if kind == 'file' else []
            moved = [x.split()[1].rstrip(':') for x in moves if x.startswith(('move .', 'remove '))]
            stays = ['stays .sdlc/_templates/feature.md: no file of SDLC; it stays in git, and git ignores a new file beside it',
                     'stays .sdlc/own.txt: no file of SDLC; git ignores it after the move']
            for line in ['would ' + x for x in moves] + stays:
                expect('\n' + line in '\n' + out, 'preview, %s: no line `%s`: %s' % (kind, line, out))
            rc, out, err = _move(run, root, apply=True)
            expect(rc == 0 and all('\n' + x in '\n' + out for x in ['done: ' + x for x in moves] + stays), 'apply, %s: %d %s %s' % (kind, rc, out, err))
            expect('check by hand: a moved line of docs/work/CONTEXT.md names a path that may have changed: - Evals' in err, 'apply, %s: %s' % (kind, err))
            entry, hand = _text(root, 'docs/work/CONTEXT.md'), _text(root, 'docs/work/by-hand.md')
            expect(MOVE_HAND in entry and 'Ask Ada first.\n' in entry and '`sdlc:ticket` skill' in entry and hand.startswith('By hand, ours.\n')
                   and 'router' not in hand and _text(root, 'docs/work/gate-ledger.jsonl') == MOVE_LEDGER, 'apply, %s: %r %r' % (kind, entry, hand))
            expect(MOVE_SETTINGS in roots.read_config(os.path.join(root, '.sdlc')) and _text(root, SDLC_CONFIG_PATH) == 'plugin_min: 1.22.0\n',
                   'apply, %s: the settings are %r' % (kind, roots.read_config(os.path.join(root, '.sdlc'))))
            expect(_move_git(root, 'ls-files', '.sdlc').split() == ['.sdlc/_templates/feature.md', SDLC_CONFIG_PATH], 'apply, %s: git has %s' % (
                kind, _move_git(root, 'ls-files', '.sdlc')))
            left = {k: v for k, v in _snapshot(root).items() if k.startswith('.sdlc/') and v is not None}
            ignored = _move_git(root, 'ls-files', '-o', '--', '.sdlc').splitlines()  # with own.txt
            expect(set(MOVE_IGNORED) < set(ignored) and left == {**{k: before[0][k] for k in ignored + ['.sdlc/_templates/feature.md']},
                                                                 SDLC_CONFIG_PATH: b'plugin_min: 1.22.0\n'}, 'apply, %s: .sdlc/ holds %s' % (kind, sorted(left)))
            expect([k for k in before[0] if k.startswith('.sdlc/') and before[0][k] is not None and k not in left] == [
                k for k in before[0] if k in moved], 'apply, %s: other files are gone' % kind)
            expect(not any(c.path == ROUTES_PATH and _changed(c) for c in plan(root)), 'apply, %s: the block of AGENTS.md is stale' % kind)
            expect(not re.search(r'\]\(\.sdlc/', _text(root, 'AGENTS.md')), 'apply, %s: AGENTS.md still links .sdlc/' % kind)
            expect(_text(root, '.gitignore') == '*.log\n/.sdlc/\n__pycache__/\n', 'apply, %s: .gitignore is %r' % (kind, _text(root, '.gitignore')))
            got = re.sub(r'(?m)^[AMDR]  .*\n', '', _move_git(root, 'status', '--porcelain', '-uall'))
            expect(got == '', 'apply, %s: not in git: %s' % (kind, got))
            old = os.path.join(os.path.dirname(root), 'old-plugin')
            for version, refused in (('1.21.0', True), ('1.22.0', False)):
                _put(old, '.codex-plugin/plugin.json', '{"version": "%s"}' % version)
                expect(bool(plugin_min.refusal(root, old, 'codex')) == refused, 'sdlc %s: %s' % (version, plugin_min.refusal(root, old, 'codex')))
            after = _move_state_of(root)
            for kw in ({}, {'apply': True}):
                rc, out, err = _move(run, root, **kw)
                expect(rc == 0 and out.endswith('nothing to move\n') and _move_state_of(root) == after, 'a second run, %s: %d %s %s' % (kind, rc, out, err))
            rc, out, err = _move(run, root, finish=True)
            expect(rc == 0 and 'removed .sdlc/config' in out and _move_git(root, 'ls-files', '.sdlc') == '.sdlc/_templates/feature.md\n'
                   and not _exists(root, SDLC_CONFIG_PATH), 'finish, %s: %d %s %s' % (kind, rc, out, err))
            after = _move_state_of(root)
            for kw, says in (({'finish': True}, 'nothing to finish'), ({'apply': True}, 'nothing to move')):
                rc, out, err = _move(run, root, **kw)
                expect(rc == 0 and says in out and _move_state_of(root) == after, 'after finish, %s: %d %s %s' % (kind, rc, out, err))
            _put(root, 'AGENTS.md', _text(root, 'AGENTS.md').replace('# ours\n', 'no_such: key\n'))
            rc, out, err = _move(run, root)
            expect(rc == 1 and '`no_such:` is no setting' in err, 'after finish, a block that cannot be used, %s: %d %s %s' % (kind, rc, out, err))
        # the command line
        root = make()
        for args, says in (((), 'would move the settings'), (('--apply',), 'done: move the settings'), (('--finish',), 'removed .sdlc/config')):
            r = subprocess.run([sys.executable, os.path.abspath(__file__), 'move-state', *args], cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            expect(r.returncode == 0 and says in r.stdout.decode(), 'move-state %s: %d %s' % (args, r.returncode, r.stdout.decode()))
        # a block of AGENTS.md edited by hand is named once and kept
        root = make()
        _put(root, 'AGENTS.md', _text(root, 'AGENTS.md').replace('## Work records\n', '## Work records\nMine.\n'))
        os.remove(os.path.join(root, *roots.OLD_LEDGER.split('/')))
        rc, out, err = _move(run, root, apply=True)
        expect(rc == 0 and err.count('edited AGENTS.md: ') == 1 and '\nMine.\n' in _text(root, 'AGENTS.md'), 'an edited block: %d %s' % (rc, err))
        # a project whose files are not as setup leaves them: no .gitignore, a guide without a block and one without a line of its own, one that
        # is gone, no ticket folder yet, and another block that setup would refresh
        root = make()
        shutil.rmtree(os.path.join(root, 'docs/work'))
        _put(root, '.sdlc/CONTEXT.md', 'All ours.\n')
        _put(root, '.sdlc/INSTRUCTIONS.md', _text(root, '.sdlc/INSTRUCTIONS.md').replace('Ask Ada first.\n', ''))
        for path in ('.gitignore', '.sdlc/by-hand.md'):
            os.remove(os.path.join(root, *path.split('/')))
        _put(root, SDLC_CONFIG_PATH, MOVE_SETTINGS + 'top_level_allow: .sdlc/keep\n# ' + 'x' * 1500 + '\n')
        _put(root, 'docs/specs/new.md', '# New\n')
        entry = _text(root, 'AGENTS.md')
        _put(root, 'AGENTS.md', _replace_region(entry, find_block(entry).block, _region(TEMPLATE_VERSION - 1, 'older text\n')))
        index = _text(root, 'docs/INDEX.md')
        rc, out, err = _move(run, root, apply=True)
        expect(rc == 0 and 'All ours.\n' in _text(root, 'docs/work/CONTEXT.md') and _text(root, 'docs/work/gate-ledger.jsonl') == MOVE_LEDGER,
               'other files: %d %s' % (rc, err))
        expect('lines of .sdlc/INSTRUCTIONS.md' not in out and 'lines of .sdlc/by-hand.md' not in out and 'stays .sdlc/runtime' not in out
               and 'stays .sdlc/messages' not in out, 'other files: %s' % out)
        expect('names a path that may have changed: top_level_allow: .sdlc/keep' in err and 'warning: AGENTS.md: the settings block holds' in err,
               'other files: %s' % err)
        expect(any(c.path == 'docs/INDEX.md' and _changed(c) for c in plan(root)) and _text(root, 'docs/INDEX.md') == index, 'other files: the block of another file')
        expect(not any(c.path == ROUTES_PATH and _changed(c) for c in plan(root) + [_routes_for(root, [])]) and _text(root, '.gitignore') == '/.sdlc/\n', 'other files: the root block')
        # a project with settings, an AGENTS.md of its own and nothing else; a ledger that is not in git is not SDLC's to move
        root = make()
        _git(root, 'rm', '-q', '--cached', roots.OLD_LEDGER)
        _git(root, 'rm', '-q', '-r', '-f', '.sdlc/CONTEXT.md', '.sdlc/INSTRUCTIONS.md', '.sdlc/by-hand.md', '.sdlc/messages')
        _put(root, 'AGENTS.md', 'Mine.\n')
        _put(root, '.sdlc/CONTEXT.md', 'Not in git.\n')

        def stop(name):
            raise _Stopped(name)
        try:
            _move(run, root, apply=True, hook=stop)
        except _Stopped as e:
            expect(str(e) == 'settings', 'settings alone: stopped after %s' % e)
        rc, out, err = _move(run, root, apply=True)
        expect(rc == 0 and _text(root, 'AGENTS.md') == 'Mine.\n\n' + settings_block(SETTINGS_HEADING + MOVE_SETTINGS), 'settings alone: %d %s %r' % (
            rc, err, _text(root, 'AGENTS.md')))
        expect('stays .sdlc/gate-ledger.jsonl' in out and _exists(root, roots.OLD_LEDGER) and not _exists(root, 'docs/work/gate-ledger.jsonl'),
               'settings alone: the ledger: %s' % out)
        expect(not _exists(root, 'docs/work/CONTEXT.md') or 'Not in git.' not in _text(root, 'docs/work/CONTEXT.md'), 'settings alone: a guide that is not in git')
        # git takes the files of the move although a line ignores them
        root = make()
        _put(root, '.gitignore', _text(root, '.gitignore') + '/AGENTS.md\n/.gitignore\n/docs/work/\n')
        for path in ('AGENTS.md', '.gitignore', 'docs/work'):
            _git(root, 'rm', '-r', '-q', '--cached', path)
        rc, out, err = _move(run, root, apply=True)
        got = _move_git(root, 'ls-files', 'AGENTS.md', '.gitignore', 'docs/work').split()
        expect(rc == 0 and got == ['.gitignore', 'AGENTS.md', 'docs/work/CONTEXT.md', 'docs/work/by-hand.md', 'docs/work/gate-ledger.jsonl'],
               'ignored files of the move: %d %s %s' % (rc, err, got))
        # a version is compared by number
        root = make()
        _put(root, SDLC_CONFIG_PATH, MOVE_SETTINGS + 'plugin_min: 1.9\n')
        rc, out, err = _move(run, root)
        expect(rc == 0 and 'leave `plugin_min: 1.22.0`' in out, 'a lower plugin_min: %d %s %s' % (rc, out, err))
        # a higher one stands in the block, with a remark, or in the file beside the block
        for block, beside in (('plugin_min: 1.30\n', None), ('plugin_min: 1.30  # the team\n', None), ('', 'plugin_min: 1.30\n')):
            root = make('block')
            _put(root, 'AGENTS.md', _text(root, 'AGENTS.md').replace('# ours\n', '# ours\n' + block))
            if beside:
                _put(root, SDLC_CONFIG_PATH, beside)
            rc, out, err = _move(run, root, apply=True)
            expect(rc == 0 and _text(root, SDLC_CONFIG_PATH) == 'plugin_min: 1.30\n', 'a higher plugin_min beside or in the block (%r, %r): %d %s %r' % (
                block, beside, rc, err, _text(root, SDLC_CONFIG_PATH)))
        # settings with other line ends, or none on the last line, stopped after the first step too; and an AGENTS.md that is missing or blank
        def halt(name):
            raise _Stopped(name)
        whole = settings_block(SETTINGS_HEADING + MOVE_SETTINGS)
        for settings, entry, want in ((MOVE_SETTINGS.replace('\n', '\r\n'), 'Mine.\n', 'Mine.\n\n' + whole),
                                      (MOVE_SETTINGS, 'Mine.\r\n', ('Mine.\n\n' + whole).replace('\n', '\r\n')),
                                      (MOVE_SETTINGS.rstrip('\n'), 'Mine.\n', 'Mine.\n\n' + whole),
                                      (MOVE_SETTINGS, None, whole), (MOVE_SETTINGS, '\n', '\n' + whole)):
            root = make()
            for path, text in ((SDLC_CONFIG_PATH, settings), ('AGENTS.md', entry)):
                full = os.path.join(root, *path.split('/'))
                os.remove(full)
                if text is not None:
                    with open(full, 'wb') as f:
                        f.write(text.encode())
            try:
                _move(run, root, apply=True, hook=halt)
            except _Stopped as e:
                expect(str(e) == 'settings', 'line ends (%r, %r): stopped after %s' % (settings[-8:], entry, e))
            rc, out, err = _move(run, root, apply=True)
            with open(os.path.join(root, 'AGENTS.md'), 'rb') as f:
                got = f.read().decode()
            expect(rc == 0 and got == want, 'line ends (%r, %r): %d %s %r' % (settings[-8:], entry, rc, err, got))
        # a higher plugin_min: stays, wherever it is, and the new ledger keeps its later lines
        root = make()
        _put(root, SDLC_CONFIG_PATH, MOVE_SETTINGS + 'plugin_min: 1.30\n')
        _put(root, 'docs/work/gate-ledger.jsonl', '{"to": "b", "rc": 0}\n{"to": "c", "rc": 0}\n')
        rc, out, err = _move(run, root, apply=True)
        expect(rc == 0 and _text(root, SDLC_CONFIG_PATH) == 'plugin_min: 1.30\n', 'a higher plugin_min: %d %s %s' % (rc, err, _text(root, SDLC_CONFIG_PATH)))
        expect(_text(root, 'docs/work/gate-ledger.jsonl') == '{"to": "a", "rc": 0}\n{"to": "b", "rc": 0}\n{"to": "c", "rc": 0}\n',
               'two ledgers: %s' % _text(root, 'docs/work/gate-ledger.jsonl'))
        # a landing that began with the old settings writes its ledger line in the old place: a second run brings it, last
        _put(root, 'docs/work/gate-ledger.jsonl', '{"at": "2026-01-01", "to": "a"}\n{"at": "2026-01-03", "to": "c"}')
        _put(root, roots.OLD_LEDGER, '{"at": "2026-01-02", "to": "b"}\n{"at": "2026-01-04", "to": "d"}\n')
        _git(root, 'add', '-f', roots.OLD_LEDGER)
        rc, out, err = _move(run, root)
        expect(rc == 0 and out.count('would ') == 1 and 'would move .sdlc/gate-ledger.jsonl' in out, 'a line in the old ledger, preview: %d %s %s' % (rc, out, err))
        rc, out, err = _move(run, root, apply=True)
        expect(rc == 0 and re.findall(r'"to": "(.)"}\n', _text(root, 'docs/work/gate-ledger.jsonl')) == list('abcd') and not _exists(root, roots.OLD_LEDGER),
               'a line in the old ledger: %d %s %r' % (rc, err, _text(root, 'docs/work/gate-ledger.jsonl')))
        for text, want in (('', '/.sdlc/\n'), ('a', 'a\n/.sdlc/\n'), ('.sdlc/\n!.sdlc/config\n', '.sdlc/\n'), ('/.sdlc/x\r\nb\r\n', '/.sdlc/\r\nb\r\n'),
                           ('.sdlc/x\n.sdlc/y\n', '/.sdlc/\n'), ('.sdlc-old/\n', '.sdlc-old/\n/.sdlc/\n')):
            expect(_ignore_text(text) == want and _ignore_text(want) == want, '.gitignore %r becomes %r' % (text, _ignore_text(text)))


class _Stopped(Exception):
    pass


def gate_move_stopped(run):
    """T-1339: move-state stopped after any step and started again ends as a run that was not stopped, and --finish waits for it."""
    with _move_base() as make:
        for kind in ('file', 'block'):
            whole, steps = make(kind), []
            rc, out, err = _move(run, whole, apply=True, hook=steps.append)
            want = _move_state_of(whole)
            for step in ['one line', 'one line in git', 'ledger', 'lines of .sdlc/CONTEXT.md', 'lines of .sdlc/by-hand.md', 'guidance', 'new files in git', 'removed .sdlc/CONTEXT.md',
                         'removed .sdlc/messages/CONTEXT.md', 'ignore', 'entry'] + (['settings'] if kind == 'file' else []):
                expect(rc == 0 and step in steps, 'steps, %s: no `%s` in %s: %s' % (kind, step, steps, err))

            def stopped(n, step):
                root, left = make(kind), iter(range(n + 1))

                def stop(name):
                    if next(left) == n:
                        raise _Stopped(name)
                try:
                    _move(run, root, apply=True, hook=stop)
                    expect(False, 'stop after %s, %s: it did not stop' % (step, kind))
                except _Stopped:
                    pass
                if step == 'one line in git':
                    expect(MOVE_SETTINGS in _move_git(root, 'show', ':AGENTS.md'), 'stop after %s, %s: git has the line alone' % (step, kind))
                if step != steps[-1]:
                    half = _move_state_of(root)
                    for kw, code, says in (({'finish': True}, 1, 'the move is not complete'), ({}, 0, 'would ')):
                        rc, out, err = _move(run, root, **kw)
                        expect(rc == code and says in out + err and 'stays .sdlc/config' not in out and _move_state_of(root) == half, 'stop after %s, %s, %s: %d %s' % (step, kind, kw, rc, err))
                rc, out, err = _move(run, root, apply=True)
                got = _move_state_of(root)
                expect(rc == 0 and got == want, 'stop after %s, %s: %d %s %s' % (step, kind, rc, err, sorted(
                    k for k in {**got[0], **want[0]} if got[0].get(k) != want[0].get(k)) or got[1]))
            # Try a partially carried file first: both a premature finish and a
            # double carry show up here. Stop at the first failure without
            # starting other copies. A good move still visits every step.
            first = steps.index('lines of .sdlc/CONTEXT.md')
            for n in sorted(range(len(steps)), key=lambda i: i != first):
                stopped(n, steps[n])


def gate_move_refusals(run):
    """T-1339: what cannot be moved is refused before anything is written, with its name; without the rule it is not (skip)."""
    def edit(path, old, new):
        def change(root):
            text = _text(root, path)
            expect(old in text, 'refusals: %s has no %r' % (path, old))
            _put(root, path, text.replace(old, new, 1))
        return change

    def link(path):
        def change(root):
            full = os.path.join(root, *path.split('/'))
            os.rename(full, full + '.real')
            os.symlink(os.path.basename(full) + '.real', full)
        return change

    def untrack(root):
        _git(root, 'rm', '-q', '--cached', SDLC_CONFIG_PATH)

    def tree(root):
        _move_git(root, 'worktree', 'add', '-q', '-b', 'lane/T-0002-b', root + '.wt/T-0002-b')
        _put(root + '.wt/T-0002-b', '.lane.json', json.dumps({'lane': 'T-0002-b', 'branch': 'lane/T-0002-b', 'into': 'main', 'kind': 'solo', 'tickets': ['T-0002']}))

    def solo(root):
        _put(root, '.git/solo_live/abc', '1')
        _put(root, '.sdlc/runtime/tasks/0002-b/x.dispatch.json', '{"attempt_id": "abc"}')

    def old_solo(root):
        solo(root)
        os.utime(os.path.join(root, '.git/solo_live/abc'), (1, 1))

    def run_mark(root):
        _put(root, '.sdlc/runtime/tasks/0002-b/solo-L2.running', '1')

    mail = '20260101T000000000000Z-ada-hello'
    rows = [
        ('link', 'file', link('AGENTS.md'), 'AGENTS.md is a symbolic link'),
        ('link', 'file', link(SDLC_CONFIG_PATH), '.sdlc/config is a symbolic link'),
        ('both', 'block', lambda root: _put(root, SDLC_CONFIG_PATH, 'max_writers: 9\n'), '.sdlc/config:1: `max_writers: 9` is a second place'),
        ('work-root', 'file', edit(SDLC_CONFIG_PATH, 'work_root: docs/work\n', ''), 'run tickets.py migrate-work-root first'),
        ('typed', 'file', edit(LAYOUT_PATH, '- INDEX.md\n', ''), 'run onboard.py migrate-context --apply first'),
        ('untracked', 'file', untrack, '.sdlc/config is not in git'),
        ('malformed', 'file', edit('.sdlc/CONTEXT.md', END_MARKER, ''), '.sdlc/CONTEXT.md: '),
        ('edited', 'file', edit('.sdlc/INSTRUCTIONS.md', '## Procedures\n', '## Procedures\nMine.\n'), '.sdlc/INSTRUCTIONS.md: the managed block was edited by hand'),
        ('lane', 'file', tree, 'open: lane T-0002-b ('),
        ('run', 'file', run_mark, 'open: run solo-L2 of 0002-b ('),
        ('solo', 'file', solo, 'open: run solo of 0002-b ('),
        ('mail', 'file', lambda root: _put(root, '.sdlc/messages/new/bob/%s.md' % mail, 'x'), 'open: unread message %s for bob' % mail),
        ('solo', 'file', lambda root: _put(root, '.git/solo_live/abd', '1'), 'open: run solo of an unknown ticket ('),
        (None, 'file', edit(LAYOUT_PATH, '## Kinds\n', '## Kinds\n\n| a |\n'), 'docs/layout.md:'),
        (None, 'block', edit('AGENTS.md', '# ours\n', 'no_such: key\n'), '`no_such:` is no setting'),
        (None, 'file', edit(SDLC_CONFIG_PATH, '# ours\n', '# ours\nno_such: key\n'), '.sdlc/config:3: `no_such:` is no setting'),
        (None, 'file', lambda root: os.remove(os.path.join(root, '.sdlc/config')), 'there are no project settings'),
        (None, 'file', lambda root: _put(root, 'AGENTS.md', roots.SETTINGS_START + '\n'), 'AGENTS.md:1: the settings block has only this marker'),
    ]
    with _move_base() as make:
        for rule, kind, change, says in rows:
            root = make(kind)
            change(root)
            before = _move_state_of(root)
            for kw in ({}, {'apply': True}):
                rc, out, err = _move(run, root, **kw)
                expect(rc == 1 and says in err and _move_state_of(root) == before and ('would ' in out) == ('open: ' in err and not kw), 'refusal `%s` (%s): %d %s %s' % (says, kw, rc, out, err))
            if rule:
                rc, out, err = _move(functools.partial(_move_state, skip=frozenset({rule})), root)
                expect(says not in err, 'without the rule %s it still says `%s`' % (rule, says))
        root = make()  # neither is a folder that is no lane, or a lane whose folder is gone
        _move_git(root, 'worktree', 'add', '-q', '--detach', root + '.plain')
        tree(root)
        shutil.rmtree(root + '.wt/T-0002-b')
        old_solo(root)
        rc, out, err = _move(run, root)
        expect(rc == 0, 'a solo that ended without a record: %d %s' % (rc, err))
        # in the lane that is the move: that lane, and its runs in the main checkout, are not in the way; another lane's are
        root = make()
        _put(root, 'docs/work/0002-b/handoff.md', '---\nid: T-0002\n---\n')
        for prepare in (tree, run_mark, solo):
            prepare(root)
        lane = root + '.wt/T-0002-b'
        for rule, says in (('own-lane', 'open: lane T-0002-b'), ('own-run', 'open: run solo-L2 of 0002-b'), ('own-run', 'open: run solo of 0002-b')):
            rc, out, err = _move(functools.partial(_move_state, skip=frozenset({rule})), lane)
            expect(rc == 1 and says in err, 'in the lane, without the rule %s: %d %s' % (rule, rc, err))
        _put(root, '.sdlc/runtime/tasks/0003-c/solo-L1.running', '1')
        _put(root, 'docs/work/0003-c/handoff.md', '---\nid: T-0003\n---\n')
        rc, out, err = _move(run, lane)
        expect(rc == 1 and err.count('open: ') == 1 and 'open: run solo-L1 of 0003-c' in err, 'in the lane, with another run: %d %s' % (rc, err))
        os.remove(os.path.join(root, '.sdlc/runtime/tasks/0003-c/solo-L1.running'))
        main = _move_state_of(root)
        rc, out, err = _move(run, lane, apply=True)
        expect(rc == 0 and _move_state_of(root) == main and _text(lane, SDLC_CONFIG_PATH) == 'plugin_min: 1.22.0\n', 'in the lane: %d %s' % (rc, err))
        # after the merge, and before any command has written there, git still ignores what it ignored
        _move_git(lane, 'add', '-A', '--', '.', ':(exclude).lane.json')
        _move_git(lane, 'commit', '-q', '-m', 'move')
        _move_git(root, 'merge', '-q', 'lane/T-0002-b')
        got = _move_git(root, 'status', '--porcelain', '-uall')
        expect(not _exists(root, '.sdlc/.gitignore') and '.sdlc/' not in got and _text(root, '.sdlc/runtime/note.md') == 'n\n', 'after the merge: %s' % got)


# T-1400: ask, start, mode and onboard.sh. A gate takes the functions to put in place of the module's own, {} for the real run.
OWN_FILES = {'AGENTS.md': '# Mine\n\nMy rules.', 'CLAUDE.md': 'Be kind.\n', 'src/x.py': '1\n',
             SETTINGS_PATH: '{"env": {"agent": "in"}, "model": "x"}\n'}


@contextlib.contextmanager
def _swapped(swaps):
    saved = {name: globals()[name] for name in swaps}
    globals().update(swaps)
    try:
        yield
    finally:
        globals().update(saved)


@contextlib.contextmanager
def _env(**values):
    saved = {k: os.environ.get(k) for k in values}
    os.environ.update(values)
    try:
        yield
    finally:
        for k, v in saved.items():
            os.environ.pop(k, None)
            if v is not None:
                os.environ[k] = v


def _said(fn, *args, **kw):
    out, err = io.StringIO(), io.StringIO()
    rc = fn(*args, out=out, err=err, **kw)
    return rc, out.getvalue(), err.getvalue()


def _script(name, cwd, *args, **kw):
    """(exit status, stdout, stderr) of a script of this folder, run in cwd with the text answers on its standard input."""
    here = os.path.dirname(os.path.abspath(__file__))
    head = ['sh'] if name.endswith('.sh') else [sys.executable]
    r = subprocess.run(head + [os.path.join(here, name)] + list(args), cwd=cwd, input=kw.get('answers', '').encode(), stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE, timeout=120)
    return r.returncode, r.stdout.decode('utf-8'), r.stderr.decode('utf-8')


def _state(root):
    """_snapshot, with the permissions of every file."""
    return _snapshot(root), {f: os.stat(os.path.join(root, *f.split('/'))).st_mode for f in _files(root)}


def _is_mode(root, mode, agent, path=SETTINGS_PATH):
    return json.loads(_text(root, path))['agent'] == agent and block_mode(_text(root, 'AGENTS.md')) == mode


def _printed_command(root, text, what):
    """Run the last command line of this script that text names, as a person who pastes it; its exit status."""
    lines = re.findall(r'python3 (\S*onboard\.py .*)', text)
    expect(lines, '%s: no command is named: %r' % (what, text))
    args = shlex.split(lines[-1])
    return _script('onboard.py', root, *args[1:])[0]


def gate_ask(swaps):
    with _swapped(swaps):
        with _fixture() as root:
            before = _state(root)
            rc, out, err = _said(run_ask, root)
            lines = out.splitlines()
            expect(rc == 0 and err == '' and len(lines) == 5 and lines[0].endswith('?'), 'ask: exit %d, %r' % (rc, out))
            for line, name in zip(lines[1:4], ('live', 'hybrid', 'factory')):
                expect(re.fullmatch(r'  %s +[A-Z][^.]+\.' % name, line), 'ask: %s is not explained in one sentence: %r' % (name, line))
            for env in ({'SDLC_BACKEND': 'codex'}, {'CODEX_THREAD_ID': 't'}, {'CODEX_SANDBOX': 's'}):
                with _env(**env):
                    rc, out, err = _said(run_ask, root)
                named = re.search(r'Read (\S+) and work as it says', out)
                expect(rc == 3 and 'Codex has no setting for a session agent' in out and named and os.path.isfile(named.group(1)),
                       'ask under Codex (%s): exit %d, %r' % (env, rc, out))
            with _env(SDLC_BACKEND='claude', CODEX_THREAD_ID='t'):
                expect(_said(run_ask, root)[0] == 0, 'ask: SDLC_BACKEND=claude does not decide')
            expect(_state(root) == before, 'ask wrote something')
        for path in ('.claude/settings.json', '.claude/settings.local.json'):
            for agent in ('sdlc:hybrid', 'mine'):
                with _fixture({path: '{"agent": "%s"}\n' % agent}) as root:
                    rc, out, err = _said(run_ask, root)
                    expect(rc == 3 and '%s already names the session agent %s' % (path, agent) in out, 'ask with %s: exit %d, %r' % (agent, rc, out))
        with _fixture({SETTINGS_PATH: '{"agent": '}) as root:
            rc, out, err = _said(run_ask, root)
            expect(rc == 1 and out == '' and SETTINGS_PATH in err, 'ask with a broken settings file: exit %d, %r' % (rc, err))
    with _fixture() as root:
        plain = os.path.join(os.path.dirname(root), 'plain')
        os.mkdir(plain)
        rc, out, err = _script('onboard.py', plain, 'ask')
        expect(rc == 1 and 'not a Git work tree' in err and not os.listdir(plain), 'ask outside Git: exit %d, %r' % (rc, err))
        rc, out, err = _script('onboard.py', plain, 'ask', '--git-init')
        expect(rc == 0 and QUESTION in out and os.listdir(plain) == ['.git'], 'ask --git-init: exit %d, %r' % (rc, err))


LIGHT_ENDING = 'There is no ticket folder yet. The first ticket makes it, with the files in docs/ that it needs.\n'
LIGHT_FILES = ['.claude/settings.json', 'AGENTS.md', 'CLAUDE.md']
FULL_FILES = ['.claude/settings.json', 'AGENTS.md', 'CLAUDE.md', 'docs/CONTEXT.md', 'docs/CONTRIBUTING.md', 'docs/INDEX.md', 'docs/layout.md',
              'docs/tickets/CONTEXT.md', 'docs/tickets/by-hand.md']
A_TICKET = '---\nid: T-0001\ntitle: One\nstatus: ready\n---\n'
UNSET = 'Suggested: %s, because %s.\nNo mode was given, so this run takes it.\n'
NO_HINT = 'nothing here points to another mode'
UNSET_PREVIEW = 'Suggested: %s, because %s.\nNo mode was given, so the preview is for that mode; nothing is written without a yes.\n'


def _commits(root, people, days=1):
    """One empty commit for each (name, address) of people, that many days old."""
    when = '%d +0000' % (time.time() - days * 86400)
    for name, mail in people:
        with _env(GIT_AUTHOR_NAME=name, GIT_AUTHOR_EMAIL=mail, GIT_COMMITTER_NAME='c', GIT_COMMITTER_EMAIL='c@c', GIT_AUTHOR_DATE=when, GIT_COMMITTER_DATE=when):
            _git(root, '-c', 'commit.gpgsign=false', 'commit', '-q', '--allow-empty', '-m', 'x')


def gate_suggest(swaps):
    """The suggestion follows the facts of the repository, is the first choice of the question, and is what a start without a mode takes."""
    ada, bob, cyd = ('Ada', 'ada@x'), ('Bob', 'bob@x'), ('Cyd', 'cyd@x')
    test, two, three = {'tests/a.py': '1\n'}, '2 people worked here in the last 90 days', '3 people worked here in the last 90 days'
    rows = [  # files, people, days, whether there is a remote, the mode, why
        ({'docs/tickets/one/handoff.md': A_TICKET}, (ada, bob), 1, False, 'factory', 'there are tickets here already'),
        (test, (ada, bob, cyd), 100, True, 'live', NO_HINT),
        ({}, (), 1, False, 'live', NO_HINT),
        ({}, (), 1, True, 'live', NO_HINT),
        (test, (ada, ada), 1, True, 'live', NO_HINT),
        ({}, (ada, bob), 1, False, 'hybrid', two),
        (test, (ada, bob), 1, True, 'hybrid', two),
        ({}, (ada, bob, cyd), 1, False, 'hybrid', three),
        (test, (ada, bob, cyd), 1, False, 'hybrid', three),
        ({}, (ada, bob, cyd), 1, True, 'hybrid', three),
        (test, (ada, bob, cyd), 80, True, 'factory', three + ', and there are tests and a remote'),
        ({}, (ada, ('ADA', 'other@x')), 1, False, 'live', NO_HINT),
        ({}, (ada, ('A. Lovelace', 'Ada@x')), 1, False, 'live', NO_HINT),
        ({}, (ada, ('renovate[bot]', 'r@x'), ('dep', '1+dep[bot]@x')), 1, False, 'live', NO_HINT),
        ({'docs/tickets/.0001-one/handoff.md': A_TICKET}, (), 1, False, 'factory', 'there are tickets here already'),
        ({'.sdlc/one/handoff.md': A_TICKET}, (), 1, False, 'factory', 'there are tickets here already'),
        ({'w/one/handoff.md': A_TICKET, 'AGENTS.md': settings_block('work_root: w\n')}, (), 1, False, 'factory', 'there are tickets here already'),
        ({'docs/tickets/notes/a.md': 'x\n'}, (), 1, False, 'live', NO_HINT),
    ]
    with _swapped(swaps):
        for files, people, days, remote, mode, why in rows:
            with _fixture(files) as root:
                what = 'suggest with %s, %s, %d days, remote %s' % (sorted(files), people, days, remote)
                _commits(root, people, days)
                if remote:
                    _git(root, 'remote', 'add', 'up', 'https://example.org/x')
                before = _state(root)
                rc, out, err = _said(run_ask, root)
                lines = out.splitlines()
                expect(rc == 0 and lines[-1] == 'Suggested: %s, because %s.' % (mode, why), '%s: exit %d, %r %r' % (what, rc, out, err))
                expect([line.split()[0] for line in lines[1:4]] == {'live': ['live', 'hybrid', 'factory'], 'hybrid': ['hybrid', 'live', 'factory'],
                                                                   'factory': ['factory', 'live', 'hybrid']}[mode], '%s: the order is %r' % (what, lines))
                rc, out, err = _said(run_start, root, preview=True)
                expect(rc == 0 and out.startswith(UNSET_PREVIEW % (mode, why) + 'Preview of mode %s.' % mode) and '--mode %s --dry-run' % mode in out,
                       '%s: start --preview: exit %d, %r' % (what, rc, out))
                expect(_state(root) == before, '%s: it wrote something' % what)
        for path, is_test in (('test/a', True), ('src/tests/a', True), ('a/__tests__/b', True), ('spec/a.rb', True), ('test_a.py', True), ('src/test_a.py', True),
                              ('a_test.go', True), ('a.test.ts', True), ('a-spec.js', True), ('docs/specs/a.md', False), ('latest/a', False),
                              ('src/contest_a.py', False), ('testing.md', False), ('protest.md', False), ('a_test/b', False)):
            expect(bool(TEST_FILE.search(path)) == is_test, '%s: a test file is %s' % (path, not is_test))
        with _fixture() as root, _swapped({'_git_text': lambda root, *args: 'gpg: a signature\nAda\0a@x\n'}):
            expect(_recent_authors(root) == 1, 'a signature that git prints counts as a person')
        with _fixture({'docs/tickets/one/handoff.md': b'---\nid: \xff\n---\n'}) as root:
            rc, out, err = _said(run_ask, root)
            expect(rc == 0 and out.endswith('Suggested: factory, because there are tickets here already.\n'), 'a ticket that cannot be read: exit %d, %r' % (rc, out))
            _put(root, 'docs/tickets/one/handoff.md', A_TICKET)
            os.chmod(os.path.join(root, 'docs/tickets/one/handoff.md'), 0)
            expect(_said(run_ask, root)[1].endswith('Suggested: factory, because there are tickets here already.\n'), 'a ticket that may not be read')
        with _fixture({SDLC_CONFIG_PATH: 'work_root: ../out\n'}) as root:
            for fn in (run_ask, run_start):
                rc, out, err = _said(fn, root)
                expect(rc == 1 and out == '' and 'work_root' in err, '%s with settings that cannot be used: exit %d, %r, %r' % (fn.__name__, rc, out, err))
        with _fixture() as root:  # nobody to ask
            _commits(root, (ada, bob))
            before = _state(root)
            rc, out, err = _script('onboard.py', root, 'start')
            expect(rc == 1 and _state(root) == before and out.startswith(UNSET_PREVIEW % ('hybrid', two)) and 'this run takes it' not in out
                   and 'no answer, so nothing was written. To write it without the question: python3 ' in err and err.endswith('onboard.py start --mode hybrid --yes\n'),
                   'start with nobody to answer: exit %d, %r %r' % (rc, out, err))
            expect(_printed_command(root, err, 'start with nobody to answer') == 0 and _is_mode(root, 'hybrid', 'sdlc:hybrid'), 'the command of no answer: %r' % err)
        with _fixture() as root:
            _commits(root, (ada, bob))
            rc, out, err = _script('onboard.py', root, 'start', '--yes')
            expect(rc == 0 and out.startswith(UNSET % ('hybrid', two)) and _is_mode(root, 'hybrid', 'sdlc:hybrid'), 'start --yes: exit %d, %r %r' % (rc, out, err))
            os.remove(os.path.join(root, *SETTINGS_PATH.split('/')))
            for mode in ('hybrid', 'live', 'factory'):
                expect(_said(run_start, root, mode, yes=True)[0] == 0, 'no switch to %s' % mode)
                os.remove(os.path.join(root, *SETTINGS_PATH.split('/')))
                rc, out, err = _said(run_ask, root)
                expect(out.endswith('Suggested: %s, because the text in AGENTS.md is already for that mode.\n' % mode), 'set up as %s without an agent: %r' % (mode, out))
            _git(root, 'clone', '-q', '--depth', '1', 'file://' + root, root + '-shallow')
            rc, out, err = _said(run_ask, root + '-shallow')
            expect(rc == 0 and out.endswith('Suggested: live, because %s.\n' % NO_HINT), 'a shallow clone: exit %d, %r' % (rc, out))


def gate_light(swaps):
    """A first setup as live is light, complete for check, and stays light until something needs the other files."""
    with _swapped(swaps):
        with _fixture() as root:
            expect(_said(run_start, root, 'live', yes=True)[0] == 0 and _files(root) == LIGHT_FILES, 'start live wrote %s' % _files(root))
            text, first = _text(root, 'AGENTS.md'), _state(root)
            expect('docs/CONTEXT.md' not in text and roots.LIGHT in text.splitlines() and '\n\n\n' not in text and TALK_SECTION in text
                   and '\nManaged by SDLC onboard, template %d.\n' % TYPED_VERSION in text and PRECEDENCE_SENTENCE in text and '<N>' not in text,
                   'the light text: %r' % text)
            _move_git(root, 'add', '-A')
            _move_git(root, 'commit', '-q', '-m', 'x')
            _light_stays(root)
            _git(root, 'clone', '-q', root, root + '-clone')
            _light_stays(root + '-clone')
            with _env(SDLC_BACKEND='codex'):
                expect(_call(run_check, root, REAL)[0] == 0 and _said(run_start, root, yes=True)[1].startswith('Nothing to change.\n') and _state(root) == first,
                       'a light setup under Codex')
            for cmd in ('migrate-context', 'move-state'):
                expect(_script('onboard.py', root, cmd) == (0, 'light setup: there is nothing to move\n', '') and _state(root) == first, cmd)
            os.remove(os.path.join(root, *SETTINGS_PATH.split('/')))
            for run in ((run_setup, {}), (run_check, {})):
                rc, out, err = _call(run[0], root, REAL, **run[1])
                expect(rc == 0 and _files(root) == LIGHT_FILES[1:] and _text(root, 'AGENTS.md') == text, 'no agent, %s: exit %d, %r' % (run[0].__name__, rc, out))
            rc, out, err = _call(run_setup, root, REAL, init=True)
            expect(rc == 0 and _state(root) == first and 'so the mode is live; to switch: /sdlc:onboard mode hybrid' in err, 'setup --init again: %r, %r' % (_files(root), err))
            expect(run_remove(root, yes=True, out=io.StringIO(), err=io.StringIO()) == 0 and _files(root) == LIGHT_FILES[:2], 'remove: %s' % _files(root))
            expect(_said(run_start, root, 'live', yes=True)[0] == 0 and _files(root) == LIGHT_FILES, 'live after remove: %s' % _files(root))
        for files, kw in (({}, {'mode': 'live'}), ({SETTINGS_PATH: '{"agent": "sdlc:live"}\n'}, {})):
            with _fixture(files) as root:
                expect(_call(run_setup, root, REAL, init=True, **kw)[0] == 0 and _files(root) == LIGHT_FILES, 'setup --init %s: %s' % (kw, _files(root)))
        with _fixture(dict(OWN_FILES, **{'docs/a.md': '# a\n', 'docs/tickets/x.txt': 'x\n'})) as root:
            expect(_said(run_start, root, 'live', yes=True)[0] == 0 and _files(root) == sorted(list(OWN_FILES) + ['docs/a.md', 'docs/tickets/x.txt'])
                   and _text(root, 'AGENTS.md').startswith(OWN_FILES['AGENTS.md'] + '\n<!--'), 'own files: %s' % _files(root))
            _light_stays(root)
        with _fixture({SETTINGS_PATH: '{'}) as root:
            _put(root, 'AGENTS.md', wrap_block(roots.LIGHT + '\n', TYPED_VERSION))
            expect(session_mode(root) == 'live', 'a broken settings file changes the text of a light setup')
        _gate_not_light()
        with _env(SDLC_BACKEND='codex'), _fixture() as root:
            rc, out, err = _script('onboard.py', root, 'setup', '--init', '--mode', 'live')
            expect(rc == 1 and _files(root) == [] and 'Codex has no setting for a session agent' in err, 'Codex, setup --init --mode live: exit %d, %r' % (rc, err))


def _light_stays(root):
    """check calls the light setup complete, and no run without a reason adds a file."""
    before = _state(root)
    rc, out, err = _call(run_check, root, REAL)
    expect(rc == 0 and out == 'current AGENTS.md\ncurrent CLAUDE.md\ncurrent .claude/settings.json\n' and 'differs' not in err, 'light, check: exit %d, %r %r' % (rc, out, err))
    for fn, kw in ((run_setup, {}), (run_setup, {'init': True}), (run_setup, {'init': True, 'mode': 'live'})):
        rc, out, err = _call(fn, root, REAL, **kw)
        expect(rc == 0 and out == '' and '--init would' not in err and _state(root) == before, 'light, setup %s: exit %d, %r %r' % (kw, rc, out, err))
    for rc, out, err in (_said(run_start, root, yes=True), _said(run_start, root, 'live', yes=True), _said(run_mode, root, 'live')):
        expect(rc == 0 and out.startswith('Nothing to change.\n') and LIGHT_ENDING in out and _state(root) == before, 'light again: exit %d, %r %r' % (rc, out, err))


def _gate_not_light():
    """What was there before the light setup, or a repository that has or needs the other files, gets or keeps them."""
    settings = {SETTINGS_PATH: '{"agent": "sdlc:live"}\n'}
    rows = [('a layout', {LAYOUT_PATH: LAYOUT_TEMPLATE}, 'docs/CONTEXT.md'), ('the v1 set', {'docs/AGENTS.md': 'x\n'}, 'docs/CLAUDE.md'),
            ('a ticket', {'docs/tickets/one/handoff.md': A_TICKET}, LAYOUT_PATH), ('settings in the old file', {SDLC_CONFIG_PATH: 'work_root: docs/w\n'}, LAYOUT_PATH),
            ('settings without a work_root', {'AGENTS.md': settings_block('lane_landing: local\n')}, LAYOUT_PATH),
            ('an sdlc part that is not light', {'AGENTS.md': wrap_block('x\n', TYPED_VERSION)}, LAYOUT_PATH)]
    for what, files, made in rows:
        with _fixture(dict(files, **settings)) as root:
            rc, out, err = _call(run_setup, root, REAL, init=True)
            expect(rc == 0 and made in _files(root) and roots.LIGHT not in _text(root, 'AGENTS.md'), '%s: exit %d, %s %r' % (what, rc, _files(root), err))
    with _fixture(settings) as root:
        _git(root, 'update-ref', 'refs/sdlc/ids/T-0001', _move_git(root, 'hash-object', '-w', '-t', 'blob', '/dev/null').strip())
        expect(_call(run_setup, root, REAL, init=True)[0] == 0 and LAYOUT_PATH in _files(root), 'ids of tickets on another branch: %s' % _files(root))
    with _fixture(dict(settings, **{'RULES.md': 'x\n'})) as root:
        os.symlink('RULES.md', os.path.join(root, 'AGENTS.md'))
        expect(_call(run_setup, root, REAL, init=True)[0] == 0 and LAYOUT_PATH in _files(root) and _text(root, 'RULES.md') == 'x\n', 'AGENTS.md is a link: %s' % _files(root))
    with _fixture({'AGENTS.md': settings_block('work_root: docs/w\n')}) as root:
        expect(_said(run_start, root, 'live', yes=True)[0] == 0 and _files(root) == LIGHT_FILES, 'own settings with a work_root: %s' % _files(root))
    with _fixture() as root:  # criterion 7: every mode that is set up with all files
        for mode in ('factory', 'live', 'hybrid', 'live'):
            expect(_said(run_start, root, mode, yes=True)[0] == 0 and _files(root) == FULL_FILES, 'all files, %s: %s' % (mode, _files(root)))
            before = _state(root)
            for rc, out, err in (_call(run_setup, root, REAL, init=True), _call(run_setup, root, REAL), _said(run_start, root, yes=True)):
                expect(rc == 0 and _state(root) == before and out[:18] in ('', 'Nothing to change.'), 'set up as %s: exit %d, %r' % (mode, rc, out))


def gate_grow(swaps):
    """The first ticket and a switch give a light setup the other files, and the way back to live loses nothing."""
    with _swapped(swaps):
        with _fixture(OWN_FILES) as light:
            expect(_said(run_start, light, 'live', yes=True)[0] == 0, 'no light setup')
            _put(light, 'docs/mine.md', '# Mine\n')
            _git(light, 'add', '-A')
            own = {f: _text(light, f) for f in ('CLAUDE.md', 'docs/mine.md', 'src/x.py')}
            for mode in ('hybrid', 'factory'):
                for how, run in (('mode', lambda root, **kw: _said(run_mode, root, mode, **kw)), ('start', lambda root, **kw: _said(run_start, root, mode, yes=True, **kw))):
                    with _copy_of(light) as root:
                        what, before = '%s %s' % (how, mode), _state(root)
                        for step in ('ready docs/layout.md', 'wrote docs/layout.md', 'wrote .claude/settings.json'):
                            rc, out, err = run(root, hook=_break_at(step))
                            expect(rc == 1 and 'nothing was changed' in err and _state(root) == before, '%s stopped at %s: exit %d, %r' % (what, step, rc, err))
                        rc, out, err = run(root)
                        expect(rc == 0 and set(FULL_FILES) <= set(_files(root)) and _is_mode(root, mode, 'sdlc:' + mode) and LIGHT_ENDING not in out
                               and out.startswith('Written: 6 new files, 2 changed. They are not committed yet.\n'), '%s: exit %d, %r %r' % (what, rc, out, err))
                        _git(root, 'add', '-A')
                        expect(_call(run_check, root, REAL)[0] == 0, '%s: check finds something' % what)
                        full = _state(root)
                        for back in ('live', mode):
                            rc, out, err = _said(run_mode, root, back)
                            expect(rc == 0 and out.startswith('Mode: ') and _is_mode(root, back, 'sdlc:' + back) and _files(root) == sorted(f for f in full[0] if full[0][f] is not None)
                                   and _call(run_check, root, REAL)[0] == 0 and roots.LIGHT not in _text(root, 'AGENTS.md'), '%s, then %s: exit %d, %r' % (what, back, rc, out))
                        expect(_state(root) == full and own == {f: _text(root, f) for f in own}, '%s: there and back differs' % what)
            with _copy_of(light) as root:
                _put(root, 'AGENTS.md', _text(root, 'AGENTS.md').replace('Open with', 'Begin with'))
                before = _state(root)
                rc, out, err = _said(run_mode, root, 'hybrid')
                expect(rc == 1 and 'edited by hand' in err and _state(root) == before, 'an edited light text: exit %d, %r' % (rc, err))
        for agent in ('{"agent": "sdlc:live"}\n', '{}\n', None, '{'):
            with _fixture() as root:
                expect(_said(run_start, root, 'live', yes=True)[0] == 0, 'no light setup')
                _put(root, SETTINGS_PATH, agent or '')
                if agent is None:
                    os.remove(os.path.join(root, *SETTINGS_PATH.split('/')))
                for cmd, says in (('roadmap', 'light setup: no ticket yet, so there is no roadmap to write\n'), ('check', 'ok: 0 tickets, roadmap current\n')):
                    expect(_script('tickets.py', root, cmd) == (0, says, '') and not _exists(root, 'docs') and not _exists(root, '.sdlc'), 'tickets.py %s in a light setup' % cmd)
                rc, out, err = _script('tickets.py', root, 'new', 'feature', 'one', 'One')
                expect(rc == 0 and out == 'docs/tickets/one/handoff.md\n' and _exists(root, 'docs/tickets/one/handoff.md')
                       and err.startswith('The first ticket needs more files than the light setup has. Written: 6 new files, 1 changed. They are not committed yet.\n')
                       and err.count('\n') == (2 if agent == '{' else 1) and ('malformed ' in err) == (agent == '{'),
                       'the first ticket, agent %s: exit %d, %r %r' % (agent, rc, out, err))
                expect(_files(root) == sorted(set(FULL_FILES + ['docs/tickets/ROADMAP.md', 'docs/tickets/one/handoff.md']) - ({SETTINGS_PATH} if agent is None else set()))
                       and block_mode(_text(root, 'AGENTS.md')) == 'live' and roots.LIGHT not in _text(root, 'AGENTS.md')
                       and (agent is None or _text(root, SETTINGS_PATH) == agent), 'the files of the first ticket, agent %s: %s' % (agent, _files(root)))
                _git(root, 'add', '-A')
                expect(_script('tickets.py', root, 'check')[0] == 0, 'tickets.py check after the first ticket')
                rc, report, _ = _call(run_check, root, REAL)
                expect(rc == 0, 'live check after the first ticket: %s' % report)
                if agent in (None, '{}\n'):
                    label = 'missing ' if agent is None else 'missing "agent" in '
                    expect(label + SETTINGS_PATH in report.splitlines(), 'missing declaration: %s' % report)
                rc, out, err = _script('tickets.py', root, 'new', 'feature', 'two', 'Two')
                expect(rc == 0 and err == '', 'the second ticket: exit %d, %r' % (rc, err))
        with _env(SDLC_BACKEND='codex'), _fixture({'AGENTS.md': 'x\n' * 300, SETTINGS_PATH: '{"agent": "sdlc:live"}\n'}) as root:
            expect(_said(run_start, root, yes=True)[0] == 0 and LAYOUT_PATH not in _files(root), 'no light setup under Codex')
            rc, out, err = _script('tickets.py', root, 'new', 'feature', 'one', 'One')
            expect(rc == 0 and LAYOUT_PATH in _files(root) and err.count('\n') == 1, 'the first ticket under Codex: exit %d, %r' % (rc, err))
        with _fixture() as root:
            expect(_said(run_start, root, 'live', yes=True)[0] == 0, 'no light setup')
            os.makedirs(os.path.join(root, 'docs', 'INDEX.md'))
            rc, out, err = _script('tickets.py', root, 'new', 'feature', 'one', 'One')
            expect(rc == 0 and out == 'docs/tickets/one/handoff.md\n' and LAYOUT_PATH not in _files(root) and 'docs/INDEX.md exists and is not a regular file' in err
                   and 'The first ticket needs' not in err and 'are not made. To make them: python3 ' in err, 'a folder where a file goes: exit %d, %r' % (rc, err))
        with _fixture({'AGENTS.md': 'x\n' * 300}) as root:
            expect(_said(run_start, root, 'live', yes=True)[0] == 0, 'no light setup')
            _put(root, 'AGENTS.md', _text(root, 'AGENTS.md').replace('Open with', 'Begin with'))
            os.chmod(os.path.join(root, 'AGENTS.md'), 0o444)
            rc, out, err = _script('tickets.py', root, 'new', 'feature', 'one', 'One')
            expect(rc == 0 and _exists(root, 'docs/tickets/one/handoff.md') and not _exists(root, LAYOUT_PATH) and 'nothing was changed' in err
                   and 'edited AGENTS.md: ' in err and 'size ' not in err and 'agent: ' not in err, 'files that cannot be written: exit %d, %r' % (rc, err))
            os.chmod(os.path.join(root, 'AGENTS.md'), 0o644)
            expect(_printed_command(root, err.replace('start\n', 'start --yes\n'), 'the first ticket') == 1 and _exists(root, LAYOUT_PATH), 'the command does not help: %r' % err)
        with _fixture() as root:  # all files and no ticket: that is not light
            expect(_said(run_start, root, 'hybrid', yes=True)[0] == 0, 'no setup')
            rc, out, err = _script('tickets.py', root, 'roadmap')
            expect(rc == 0 and out.startswith('wrote ') and _exists(root, 'docs/tickets/ROADMAP.md'), 'roadmap with all files: exit %d, %r %r' % (rc, out, err))
            for cmd in ('migrate-context', 'move-state'):
                expect('light setup' not in _script('onboard.py', root, cmd)[1], '%s with all files' % cmd)
        with _fixture() as root:
            import pathlib
            import tickets
            expect(_said(run_start, root, 'live', yes=True)[0] == 0, 'no light setup')
            _put(root, 'AGENTS.md', _text(root, 'AGENTS.md').replace('work_root: docs/tickets\n', 'work_root: docs/tickets\nticket_store: github\n'))
            meta = tickets.parse(A_TICKET.replace('status: ready', 'status: ready\ntype: feature\nsize: L1\npriority: P2\ndepends: []\ncreated: 2026-01-01'))
            before, was = _state(root), tickets.merged_set
            try:
                tickets.merged_set = lambda *args: ([('one', meta)], {})
                for cmd in ('roadmap', 'check'):
                    rc, out, err = tickets.run(pathlib.Path(root, '.sdlc'), cmd)
                    expect(rc == 0 and _state(root) == before, 'tickets.py %s with an issue and no ticket here: exit %s, %r %r' % (cmd, rc, out, err))
            finally:
                tickets.merged_set = was


def gate_start(swaps):
    """start sets a repository up in one run, asks once, writes all or nothing, and its preview fits on a screen."""
    with _swapped(swaps):
        _gate_preview_size()
        with _fixture(OWN_FILES) as root:
            before = _state(root)
            for step in ('ready docs/CONTEXT.md', 'ready .claude/settings.json', 'wrote AGENTS.md', 'wrote docs/layout.md', 'wrote .claude/settings.json'):
                rc, out, err = _said(run_start, root, 'hybrid', yes=True, hook=_break_at(step))
                expect(rc == 1 and 'nothing was changed' in err and _state(root) == before, 'start stopped at %s: exit %d, %r, %r' % (step, rc, err, _files(root)))
        for mode, agent, others in (('live', 'sdlc:live', ('hybrid', 'factory')), ('hybrid', 'sdlc:hybrid', ('live', 'factory')),
                                    ('factory', 'sdlc:factory', ('live', 'hybrid'))):
            with _fixture() as root:
                rc, out, err = _said(run_start, root, mode, yes=True)
                expect(rc == 0 and err == '' and _is_mode(root, mode, agent), 'start %s: exit %d, %r' % (mode, rc, err))
                expect('Preview' not in out and 'Written: %d new files, 0 changed.' % (3 if mode == 'live' else 9) in out
                       and 'Check: every file is in order.' in out and 'Mode: %s\n  set in %s\n  with its text in %s\n%sStart a new session now.' % (
                           mode, os.path.join(root, '.claude', 'settings.json'), os.path.join(root, 'AGENTS.md'), LIGHT_ENDING if mode == 'live' else '') in out,
                       'start %s: the ending is %r' % (mode, out))
                expect('To switch: /sdlc:onboard mode %s (or %s); in a terminal: python3 ' % others in out, 'start %s: how to switch: %r' % (mode, out))
                rc, out, err = _said(run_start, root, mode, yes=True)
                expect(rc == 0 and out.startswith('Nothing to change.\n') and 'Start a new session' not in out and 'Written' not in out, 'start again: %r' % out)
        with _fixture({'docs/tickets/0001-a/handoff.md': '---\nid: T-0001\ntitle: One\nstatus: ready\n---\n'}) as root:
            rc, out, err = _said(run_start, root, 'live', preview=True)
            expect('New files: 9 (4 in docs, 2 in the top folder, 2 in docs/tickets)\n' in out, 'the counts of the preview: %r' % out)
            rc, out, err = _said(run_start, root, 'live', yes=True)
            expect(rc == 0 and 'Mode: live' in out, 'a first setup beside a ticket: exit %d, %r' % (rc, err))
        with _fixture(OWN_FILES) as root:
            before = _state(root)
            for mode in ('lve', ''):
                rc, out, err = _said(run_start, root, mode, yes=True)
                expect(rc == 2 and out == '' and 'is no mode' in err, 'start with the mode %r: exit %d, %r' % (mode, rc, err))
            rc, out, err = _said(run_start, root, 'live', preview=True)
            expect(rc == 0 and err == '' and out.splitlines()[:-1] == [
                'Preview of mode live. Nothing is written yet.', 'New files: 0', 'Changed files: 3',
                '  AGENTS.md: gets an added part', '  CLAUDE.md: gets an added part', '  .claude/settings.json: session agent sdlc:live',
                'Everything you wrote yourself stays as it is.'], 'start --preview: exit %d, %r' % (rc, out))
            expect(out.splitlines()[-1].endswith('onboard.py start --mode live --dry-run'), 'start --preview: the full text: %r' % out)
            rc, out, err = _said(run_start, root, 'hybrid', preview=True)
            expect('New files: 6 (4 in docs, 2 in docs/tickets)\nChanged files: 3\n' in out, 'start --preview of hybrid: %r' % out)
            rc, full, err = _said(run_start, root, 'hybrid', dry_run=True)
            expect(rc == 0 and full.count('--- ') >= 9 and '+  "agent": "sdlc:hybrid",' in full and '+work_root: docs/tickets' in full
                   and full.count('b/AGENTS.md') == 1, 'start --dry-run: %r' % full)
            for answer in ('n', '', 'x', 'nyes'):
                rc, out, err = _said(run_start, root, 'live', read=lambda ask: answer)
                expect(all(_command('start', '--mode', m) in err for m in MODES), 'no commands after refusal')
                expect(rc == 0 and out.endswith('Nothing was written.\n'), 'the answer %r: exit %d, %r' % (answer, rc, out))

            def nobody(ask):
                raise EOFError
            rc, out, err = _said(run_start, root, 'live', read=nobody)
            expect(rc == 1 and err.endswith('onboard.py start --mode live --yes\n'), 'no answer: exit %d, %r' % (rc, err))

            def stops(ask):
                raise KeyboardInterrupt
            try:
                rc, out, err = _said(run_start, root, 'live', read=stops)
            except KeyboardInterrupt:
                rc, err = None, 'a traceback'
            expect(rc == 1 and 'no answer' in err, 'Ctrl-C at the question: %r' % err)
            expect(_state(root) == before, 'start wrote something before a yes: %r' % _files(root))

            def edits(ask):
                _put(root, 'AGENTS.md', '# Mine\n\nNew rules.')
                return 'y'
            rc, out, err = _said(run_start, root, 'live', read=edits)
            expect(rc == 1 and 'AGENTS.md changed in the meantime' in err and _text(root, 'AGENTS.md') == '# Mine\n\nNew rules.'
                   and _files(root) == sorted(OWN_FILES), 'a file that changed during the question: exit %d, %r' % (rc, err))
            rc, out, err = _said(run_start, root, 'live', read=lambda ask: ' Yes ')
            expect(rc == 0 and _text(root, 'AGENTS.md').startswith('# Mine\n\nNew rules.') and _text(root, 'CLAUDE.md').startswith('Be kind.\n')
                   and json.loads(_text(root, SETTINGS_PATH)) == {'agent': 'sdlc:live', 'env': {'agent': 'in'}, 'model': 'x'}, 'own files: exit %d, %r' % (rc, err))
            rc, out, err = _said(run_start, root, 'hybrid', preview=True)
            expect('  .claude/settings.json: session agent sdlc:live becomes sdlc:hybrid' in out and '  AGENTS.md: its sdlc part is renewed' in out,
                   'the preview of a switch: %r' % out)
            _put(root, 'docs/tickets/0001-a/handoff.md', '---\nid: T-0001\ntitle: One\nstatus: ready\n---\n')
            rc, out, err = _said(run_start, root, 'hybrid', yes=True)
            expect(rc == 0 and _is_mode(root, 'hybrid', 'sdlc:hybrid') and '  T-0001 One\n' in out, 'start switches: exit %d, %r' % (rc, out))
            rc, out, err = _said(run_start, root, yes=True)
            expect(rc == 0 and _is_mode(root, 'hybrid', 'sdlc:hybrid') and 'Mode: hybrid' in out, 'start without a mode keeps the agent: %r' % out)
        with _fixture({SETTINGS_PATH: '{"agent": "mine"}\n'}) as root:
            before = _state(root)
            rc, out, err = _said(run_start, root, 'live', yes=True)
            expect(rc == 1 and _state(root) == before and err.rstrip().endswith('start --mode live --replace-agent'), 'another agent: exit %d, %r' % (rc, err))
            rc, out, err = _said(run_start, root, 'live', replace=True, preview=True)
            expect('session agent mine becomes sdlc:live' in out and out.rstrip().endswith('--mode live --replace-agent --dry-run'), 'its preview: %r' % out)
            rc, out, err = _said(run_start, root, preview=True)
            expect(rc == 0 and out.startswith('Preview. Nothing') and out.rstrip().endswith('onboard.py start --dry-run'), 'preview without a mode: %r' % out)
            rc, out, err = _said(run_start, root, yes=True)
            expect(rc == 0 and _text(root, SETTINGS_PATH) == '{"agent": "mine"}\n' and 'Session agent: mine, which is not from sdlc.' in out
                   and out.rstrip().endswith('--replace-agent'), 'another agent stays: exit %d, %r' % (rc, out))
            rc, out, err = _said(run_start, root, 'live', replace=True, read=nobody)
            expect(rc == 1 and err.endswith('onboard.py start --mode live --replace-agent --yes\n'), 'no answer about another agent: exit %d, %r' % (rc, err))
            rc, out, err = _said(run_start, root, 'live', replace=True, yes=True)
            expect(rc == 0 and _is_mode(root, 'live', 'sdlc:live'), 'start --replace-agent: exit %d, %r' % (rc, err))
        with _fixture({SETTINGS_PATH: '[]\n'}) as root:
            for mode in ('live', None):
                rc, out, err = _said(run_start, root, mode, yes=True)
                expect(rc == 1 and 'repair ' in err and _files(root) == [SETTINGS_PATH], 'broken settings, mode %s: exit %d, %r' % (mode, rc, err))
        with _fixture({'AGENTS.md': '<!-- sdlc:settings:start -->\nno_such: 1\n<!-- sdlc:settings:end -->\n'}) as root:
            rc, out, err = _said(run_start, root, 'live', yes=True)
            expect(rc == 1 and '`no_such:` is no setting' in err and _files(root) == ['AGENTS.md'], 'a broken settings block: exit %d, %r' % (rc, err))
        with _fixture() as root:
            os.makedirs(os.path.join(root, '.claude', 'settings.json'))
            before = _state(root)
            rc, out, err = _said(run_start, root, 'live', yes=True)
            expect(rc == 1 and '.claude/settings.json is not a file; nothing was changed' in err and _state(root) == before, 'a folder there: exit %d, %r' % (rc, err))
        with _env(CODEX_THREAD_ID='t'), _fixture({'AGENTS.md': 'x\n' * 300}) as root:
            rc, out, err = _said(run_start, root, preview=True)
            expect(rc == 0 and 'AGENTS.md: gets an added part' in out and 'Left alone' not in out, 'the preview under Codex: %r' % out)
        with _env(CODEX_THREAD_ID='t'), _fixture() as root:
            rc, out, err = _said(run_start, root, 'live', yes=True)
            expect(rc == 1 and _files(root) == [] and 'Codex has no setting' in err and '/agents/live.md' in err, 'Codex with a mode: exit %d, %r' % (rc, err))
            rc, out, err = _said(run_start, root, yes=True)
            expect(rc == 0 and SETTINGS_PATH not in _files(root) and 'AGENTS.md' in _files(root) and 'no mode is set' in out
                   and '/agents/live.md' in out, 'Codex: exit %d, %r %r' % (rc, out, err))
            _put(root, 'docs/tickets/0001-a/handoff.md', '---\nid: T-0001\ntitle: One\nstatus: ready\n---\n')
            rc, out, err = _said(run_start, root, yes=True)
            expect(rc == 0 and 'Open tickets' not in out, 'Codex again, with a ticket: exit %d, %r %r' % (rc, out, err))
        with _fixture({'AGENTS.md': '# A\n'}) as root:
            os.symlink('AGENTS.md', os.path.join(root, 'CLAUDE.md'))
            rc, out, err = _said(run_start, root, 'live', preview=True)
            expect('Left alone: skipped CLAUDE.md: symbolic link' in out, 'a linked CLAUDE.md is not named: %r' % out)
            rc, out, err = _said(run_start, root, 'live', yes=True)
            expect(rc == 0 and 'Check: every file is in order.' in out, 'CLAUDE.md is a link to AGENTS.md: exit %d, %r' % (rc, out))
        with _fixture({'OTHER.md': '# A\n'}) as root:
            os.symlink('OTHER.md', os.path.join(root, 'CLAUDE.md'))
            rc, out, err = _said(run_start, root, 'live', yes=True)
            expect(rc == 1 and '  unmanaged CLAUDE.md\n' in out, 'CLAUDE.md is a link to another file: exit %d, %r' % (rc, out))
        for files in (OWN_FILES, {}):  # the first light setup, stopped after each of its steps
            for step in ('ready AGENTS.md', 'ready CLAUDE.md', 'ready .claude/settings.json', 'wrote AGENTS.md', 'wrote CLAUDE.md', 'wrote .claude/settings.json'):
                with _fixture(files) as root:
                    before = _state(root)
                    rc, out, err = _said(run_start, root, 'live', yes=True, hook=_break_at(step))
                    expect(rc == 1 and 'nothing was changed' in err and _state(root) == before and os.path.isdir(os.path.join(root, '.claude')) == (SETTINGS_PATH in files),
                           'light start stopped at %s: exit %d, %r, %r' % (step, rc, err, _files(root)))
                    rc, out, err = _said(run_start, root, 'live', yes=True)
                    expect(rc == 0 and err == '' and 'Check: every file is in order.' in out and _is_mode(root, 'live', 'sdlc:live')
                           and _files(root) == sorted(set(files) | set(LIGHT_FILES)), 'light start after a stop at %s: exit %d, %r, %r' % (step, rc, err, _files(root)))
                    expect(all(_text(root, f).startswith(files[f]) for f in files if f != SETTINGS_PATH)
                           and (not files or json.loads(_text(root, SETTINGS_PATH)) == {'agent': 'sdlc:live', 'env': {'agent': 'in'}, 'model': 'x'}),
                           'light start after a stop at %s lost something of the person' % step)


def _gate_preview_size():
    """A preview of many files, with blocks edited by hand, on a screen of 24 lines of 80 characters."""
    with _fixture() as root:
        expect(_said(run_start, root, 'factory', yes=True)[0] == 0, 'preview size: no setup')
        for home in ('specs', 'planning', 'decisions', 'goals', 'references', 'guides', 'reports'):
            _put(root, 'docs/%s/a.md' % home, '# a\n')
            _put(root, 'docs/%s/b.md' % home, '# b\n')
        _git(root, 'add', '-A')
        expect(_said(run_start, root, yes=True)[0] == 0, 'preview size: no second setup')
        for home in ('specs', 'planning', 'decisions', 'goals', 'references', 'guides', 'reports'):
            _put(root, 'docs/%s/c.md' % home, '# c\n')
        _git(root, 'add', '-A')
        for path in ('docs/CONTEXT.md', 'docs/CONTRIBUTING.md', 'CLAUDE.md'):
            _put(root, path, _text(root, path).replace(END_MARKER, 'Mine.\n' + END_MARKER))
        rc, out, err = _said(run_start, root, 'hybrid', preview=True)
        wrapped = sum(-(-len(line) // 80) for line in out.replace(os.path.abspath(__file__), '/x' * 50).splitlines())
        expect(rc == 0 and 'Changed files: 8' in out and '  and 2 more\n' in out and out.count('Left alone: ') == 2 and '\nand 1 more: ' in out and wrapped <= 24,
               'the preview takes %d lines: %s' % (wrapped, out))
        rc, out, err = _said(run_start, root, 'hybrid', yes=True)
        expect(rc == 1 and 'Check: these need your attention:\n' in out and '  edited docs/CONTEXT.md\n' in out and 'settings.json\n  ' not in out.split('Mode:')[0],
               'a check that finds something: exit %d, %r' % (rc, out))


def _break_at(step, how=None):
    def hook(now):
        if now == step:
            if how is not None:
                os.kill(os.getpid(), how)
            raise OSError('no space')
    return hook


def gate_mode_worktrees(skip):
    """A linked tree without the main branch must refuse both commands before planning, even with a valid setup."""
    with _fixture() as root:
        expect(_said(run_start, root, 'factory', yes=True)[0] == 0, 'no setup')
        _move_git(root, 'add', '-f', '.')
        _move_git(root, 'commit', '-qm', 'setup')
        main = root + " user's project"
        os.rename(root, main)
        bare = root + '.bare'
        _git(main, 'clone', '--bare', main, bare)
        separate = os.path.join(root + '-project', '.git')
        _git(main, 'clone', '--bare', main, separate)
        _git(separate, 'config', 'extensions.worktreeConfig', 'true')
        _git(separate, 'config', '--worktree', 'core.bare', 'true')
        _git(separate, 'config', '--local', '--unset', 'core.bare')
        for command in (('mode', 'live'), ('start', '--yes')):
            rc, out, err = _script('onboard.py', bare, *command)
            expect(rc == 1 and not out and 'no main checkout' in err, 'bare directory: %r' % err)
        for kind, source, tree, flags in (
                ('lane', main, main + '.wt/test', ['-b', 'lane/test']),
                ('plain', main, root + '-plain', ['--detach']),
                ('bare', bare, root + '-linked', ['--detach']),
                ('bare', separate, root + '-separate', ['--detach'])):
            _git(source, 'worktree', 'add', '-q', *flags, tree, 'HEAD')
            before = _state(main), _state(tree)
            with _swapped({'_require_main': lambda *args: None} if kind == skip else {}):
                for fn, args, kwargs, command in (
                        (run_mode, ('live',), {}, 'mode live'),
                        (run_start, ('hybrid',), dict(yes=True), 'start --mode hybrid --yes'),
                        (run_start, (), dict(preview=True), 'start --preview')):
                    rc, out, err = _said(fn, tree, *args, **kwargs)
                    where = 'no main checkout' if kind == 'bare' else 'cd %s && ' % shlex.quote(os.path.realpath(main))
                    expect(rc == 1 and not out and where in err and err.rstrip().endswith(command)
                           and (_state(main), _state(tree)) == before, '%s %s: exit %d, %r' % (kind, command, rc, err))

        # T-1635: the caller cannot read core.bare from its own worktree config.
        primary = root + '-primary'
        _git(separate, 'worktree', 'add', '-q', primary, _git_text(main, 'branch', '--show-current').strip())
        linked = root + '-separate'
        before = _state(linked)
        rc, out, err = _script('onboard.py', linked, 'mode', 'live')
        expect(rc == 1 and 'cd %s && ' % shlex.quote(os.path.realpath(primary)) in err
               and err.rstrip().endswith('mode live') and _state(linked) == before, err)
        rc, out, err = _script('onboard.py', primary, 'mode', 'live')
        expect(rc == 0 and _is_mode(primary, 'live', MODES['live']) and _state(linked) == before, err)

        # Reproduce Git 2.47's first record even on a host that always prints "bare".
        import lane_shared
        from unittest.mock import patch
        run = subprocess.run
        head = _git_text(primary, 'rev-parse', 'HEAD').strip()
        ref = _git_text(primary, 'symbolic-ref', 'HEAD').strip()

        def old_list(cmd, *args, **kwargs):
            result = run(cmd, *args, **kwargs)
            if cmd[0] == 'git' and 'worktree' in cmd and 'list' in cmd:
                binary = isinstance(result.stdout, bytes)
                listing = result.stdout.decode() if binary else result.stdout
                sep = '\0' if '-z' in cmd else '\n'
                first, _, rest = listing.partition(sep * 2)
                listing = sep.join([first.split(sep)[0], 'HEAD ' + head, 'branch ' + ref, '', rest])
                result.stdout = listing.encode() if binary else listing
            return result

        with patch.object(subprocess, 'run', old_list):
            first = lane_shared.worktrees(linked)[0]
            expect(first['bare'] and first['head'] is None and first['branch'] is None, str(first))
            _require_main(primary, 'mode', 'live')

        # Two listings of one ordinary repo, from different checkouts, cost at most one extra call.
        with patch.object(subprocess, 'run', wraps=run) as calls:
            lane_shared.worktrees(main)
            lane_shared.worktrees(root + '-plain')
            expect(calls.call_count <= 3, str(calls.call_args_list))

        # A separate Git directory with core.worktree and an absorbed submodule both name a checkout.
        external = root + '-external'
        _git(main, 'clone', '-q', '--separate-git-dir', root + '-metadata', main, external)
        _git(external, 'config', 'core.worktree', external)
        _git(main, '-c', 'protocol.file.allow=always', 'submodule', 'add', '-q', main, 'child')
        for checkout in (external, os.path.join(main, 'child')):
            tree = checkout + '-linked'
            _git(checkout, 'worktree', 'add', '-q', '--detach', tree, 'HEAD')
            _require_main(checkout, 'mode', 'live')
            expect(not lane_shared.worktrees(tree)[0]['bare'], checkout)
            rc, out, err = _said(run_mode, tree, 'live')
            expect(rc == 1 and 'cd %s && ' % shlex.quote(os.path.realpath(checkout)) in err, err)


def gate_bare_mode(fault):
    """The bare repository names the main branch, even from another checkout."""
    with _fixture() as root:
        expect(_said(run_start, root, 'factory', yes=True)[0] == 0, 'no setup')
        _move_git(root, 'add', '-f', '.')
        _move_git(root, 'commit', '-qm', 'setup')
        _git(root, 'branch', '-M', 'trunk')
        bare, main, other = root + '.bare', root + " z owner's", root + '-a'
        _git(root, 'clone', '--bare', root, bare)
        _git(bare, 'worktree', 'add', '-q', '-b', 'lane/test', other, 'HEAD')
        _git(bare, 'worktree', 'add', '-q', main, 'trunk')
        before = _state(other)
        with _swapped({'_bare_checkout': lambda cwd: other} if fault == 'wrong' else {}):
            for fn, args, kwargs, cmd in ((run_mode, ('live',), {}, 'mode live'),
                                          (run_start, ('hybrid',), dict(yes=True), 'start --mode hybrid --yes')):
                rc, out, err = _said(fn, other, *args, **kwargs)
                where = 'cd %s && ' % shlex.quote(os.path.realpath(main))
                expect(rc == 1 and where in err and err.rstrip().endswith(cmd) and _state(other) == before, err)
                rc, out, err = _said(fn, main, *args, **kwargs)
                expect(rc == 0 and MODES[args[0]] in _text(main, '.claude/settings.json') and _state(other) == before, err)
        rc, out, err = _script('onboard.py', bare, 'start', '--preview')
        expect(rc == 1 and where in err and err.rstrip().endswith('start --preview'), err)
        for case in ('lane', 'detached', 'absent'):
            if case == 'lane':
                _git(bare, 'symbolic-ref', 'HEAD', 'refs/heads/lane/test')
            elif case == 'detached':
                _git(bare, 'update-ref', '--no-deref', 'HEAD', 'refs/heads/trunk')
            else:
                _git(bare, 'symbolic-ref', 'HEAD', 'refs/heads/trunk')
                _git(main, 'switch', '-q', '--detach')
            with _swapped({'_bare_checkout': lambda cwd: main} if fault == case else {}):
                saved = _state(main)
                for fn, args in ((run_mode, ('live',)), (run_start, ('factory',))):
                    rc, out, err = _said(fn, main, *args)
                    expect(rc == 1 and 'no main checkout' in err and _state(main) == saved, case + ': ' + err)

        _git(main, 'switch', '-q', 'trunk')
        os.rename(main, main + '-moved')
        _git(root, 'clone', '-q', root, main)  # same branch name, different repository
        rc, out, err = _said(run_mode, other, 'live')
        expect(rc == 1 and 'no main checkout' in err and where not in err, 'stale registration: ' + err)


def gate_mode_switch(swaps):
    """mode changes the session agent and its text together, or neither."""
    with _swapped(swaps):
        _gate_mode_refused()
        with _fixture(OWN_FILES) as root:
            rc, out, err = _said(run_mode, root, 'live')
            expect(rc == 1 and _files(root) == sorted(OWN_FILES) and err.rstrip().endswith('start --mode live'), 'not set up: exit %d, %r' % (rc, err))
            expect(_said(run_start, root, 'factory', yes=True)[0] == 0, 'no setup')
            os.chmod(os.path.join(root, *SETTINGS_PATH.split('/')), 0o600)
            os.chmod(os.path.join(root, 'AGENTS.md'), 0o664)
            texts, first = {}, _state(root)
            for mode in ('live', 'hybrid', 'factory', 'hybrid', 'live', 'factory'):
                rc, out, err = _said(run_mode, root, mode)
                expect(rc == 0 and err == '' and _is_mode(root, mode, 'sdlc:' + mode) and out.startswith('Mode: %s\n  set in ' % mode)
                       and 'Start a new session now.' in out, 'mode %s: exit %d, %r %r' % (mode, rc, out, err))
                texts.setdefault(mode, _state(root))
                expect(_state(root) == texts[mode], 'mode %s: the second time differs' % mode)
                expect(_call(run_check, root, REAL)[0] == 0, 'mode %s: check finds something' % mode)
            expect(texts['factory'] == first and set(_files(root)) == set(first[0]) - {k for k in first[0] if k.endswith('/')}, 'there and back differs')
            rc, out, err = _said(run_mode, root, 'factory')
            expect(rc == 0 and out.startswith('Nothing to change.\n') and 'Start a new' not in out and _state(root) == first, 'the same mode: %r' % out)
            for step in ('ready AGENTS.md', 'ready .claude/settings.json', 'wrote AGENTS.md', 'wrote .claude/settings.json'):
                rc, out, err = _said(run_mode, root, 'live', hook=_break_at(step))
                expect(rc == 1 and 'no space; nothing was changed' in err and _state(root) == first, 'stopped at %s: exit %d, %r' % (step, rc, err))
            for how in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
                def missed(number, frame):
                    pass  # a signal the rule misses must not end the selftest
                held, move, remove = signal.signal(how, missed), os.replace, os.remove

                def again(old, new):
                    if old.endswith('-old'):
                        os.kill(os.getpid(), how)
                    move(old, new)

                def stuck(old, new):
                    if old.endswith('-old'):
                        raise OSError('stuck')
                    move(old, new)

                def late(path):
                    os.kill(os.getpid(), how)
                    remove(path)
                try:
                    rc, out, err = _said(run_mode, root, 'live', hook=_break_at('wrote AGENTS.md', how))
                    expect(rc == 1 and 'stopped by signal %d; nothing was changed' % how in err and _state(root) == first, 'signal %d: exit %d, %r' % (how, rc, err))
                    expect(signal.getsignal(how) is missed, 'signal %d: the handler of before is gone' % how)
                    os.replace = again
                    rc, out, err = _said(run_mode, root, 'live', hook=_break_at('wrote AGENTS.md'))
                    expect(rc == 1 and 'no space; nothing was changed' in err and _state(root) == first, 'signal %d while it puts back: exit %d, %r' % (how, rc, err))
                    os.replace = stuck
                    rc, out, err = _said(run_mode, root, 'live', hook=_break_at('wrote AGENTS.md'))
                    os.replace, kept = move, [f for f in _files(root) if f.endswith('-old')]
                    expect(rc == 1 and 'AGENTS.md could not be put back: stuck' in err and 'nothing was changed' not in err and len(kept) == 2,
                           'a file that cannot be put back: exit %d, %r, %r' % (rc, err, kept))
                    for f in _files(root):
                        if '.sdlc-' in f:
                            remove(os.path.join(root, *f.split('/')))
                    expect(_said(run_mode, root, 'factory')[0] == 0 and _state(root) == first, 'after a file that could not be put back')
                    os.remove = late
                    rc, out, err = _said(run_mode, root, 'live')
                    expect(rc == 0 and _state(root) == texts['live'], 'signal %d after the last write: exit %d, %r' % (how, rc, err))
                    os.remove = remove
                    expect(_said(run_mode, root, 'factory')[0] == 0 and _state(root) == first, 'signal %d: no way back' % how)
                finally:
                    os.replace, os.remove = move, remove
                    signal.signal(how, held)
            os.chmod(os.path.join(root, 'AGENTS.md'), 0o444)
            before = _state(root)
            rc, out, err = _said(run_mode, root, 'live')
            expect(rc == 1 and 'nothing was changed' in err and _state(root) == before, 'a read-only file: exit %d, %r' % (rc, err))
        with _fixture() as root:
            target, link = os.path.join(os.path.dirname(root), 'mine.json'), os.path.join(root, *SETTINGS_PATH.split('/'))
            _put(os.path.dirname(root), 'mine.json', '{"model": "x"}\n')
            os.mkdir(os.path.dirname(link))
            os.symlink(target, link)
            for run, mode in ((lambda: _said(run_start, root, 'live', yes=True), 'live'), (lambda: _said(run_mode, root, 'hybrid'), 'hybrid')):
                rc, out, err = run()
                expect(rc == 0 and os.path.islink(link) and os.readlink(link) == target
                       and json.loads(_text(os.path.dirname(root), 'mine.json')) == {'agent': 'sdlc:' + mode, 'model': 'x'}
                       and sorted(os.listdir(os.path.dirname(root))) == ['demo', 'mine.json'], 'a linked settings file, %s: exit %d, %r' % (mode, rc, err))
        with _fixture({SETTINGS_PATH: '{"agent": "sdlc:live"}\n', LOCAL_SETTINGS_PATH: '{"a": [{"agent": 1}], "agent" : "x", "agent"\n:"sdlc:hybrid" , "z": 1}'}) as root:
            expect(_said(run_start, root, yes=True)[0] == 0, 'local: no setup')
            rc, out, err = _said(run_mode, root, 'factory')
            expect(rc == 0 and _text(root, SETTINGS_PATH) == '{"agent": "sdlc:live"}\n' and block_mode(_text(root, 'AGENTS.md')) == 'factory'
                   and _text(root, LOCAL_SETTINGS_PATH) == '{"a": [{"agent": 1}], "agent" : "x", "agent"\n:"sdlc:factory" , "z": 1}'
                   and 'settings.local.json (only for you' in out, 'the file that wins: exit %d, %r' % (rc, _text(root, LOCAL_SETTINGS_PATH)))
            _put(root, SETTINGS_PATH, '{')
            rc, out, err = _said(run_mode, root, 'live')
            expect(rc == 1 and '%s is no valid JSON object (' % SETTINGS_PATH in err and 'repair it' in err, 'one broken settings file: exit %d, %r' % (rc, err))
        with _fixture(dict(V1_LAYOUT, **{SETTINGS_PATH: '{"agent": "sdlc:live"}\n'})) as root:
            expect(_said(run_start, root, yes=True)[0] == 0, 'v1: no setup')
            text = _text(root, 'AGENTS.md')
            rc, out, err = _said(run_mode, root, 'hybrid')
            expect(rc == 0 and json.loads(_text(root, SETTINGS_PATH)) == {'agent': 'sdlc:hybrid'} and _text(root, 'AGENTS.md') == text
                   and 'with its text' not in out, 'a repository whose text has no mode: exit %d, %r' % (rc, out))


def _gate_mode_refused():
    def marker(old, new):
        def change(root):
            _put(root, 'AGENTS.md', _text(root, 'AGENTS.md').replace(old, new, 1))
        return change

    def link(root):
        os.rename(os.path.join(root, 'AGENTS.md'), os.path.join(root, 'RULES.md'))
        os.symlink('RULES.md', os.path.join(root, 'AGENTS.md'))

    def settings_inside(root):
        text = _text(root, 'AGENTS.md')
        at = text.index('<!-- sdlc:settings:start -->')
        block = text[at:text.index('<!-- sdlc:settings:end -->') + len('<!-- sdlc:settings:end -->\n')]
        _put(root, 'AGENTS.md', text.replace(block, '').replace(END_MARKER, block + END_MARKER))

    rows = [
        (lambda root: _put(root, SETTINGS_PATH, '{"agent": "mine"}\n'), 'names the session agent mine, which is not from sdlc'),
        (lambda root: _put(root, SETTINGS_PATH, '{"agent": null}\n'), 'names the session agent None, which is not from sdlc'),
        (lambda root: _put(root, SETTINGS_PATH, '[]\n'), 'is no valid JSON object (not a JSON object); repair it'),
        (marker('Write no loose', 'Write NO loose'), 'edited by hand'),
        (marker(END_MARKER, ''), 'repair the marker lines'),
        (marker('sdlc:managed:start v7', 'sdlc:managed:start v8'), 'a newer sdlc wrote'),
        (link, 'it is a symbolic link'),
        (settings_inside, 'move the settings out of it first'),
        (marker('work_root: docs/tickets', 'no_such: 1'), '`no_such:` is no setting'),
        (lambda root: _put(root, LAYOUT_PATH, _text(root, LAYOUT_PATH).replace('## Homes\n', '## Homes\n\n- nothing\n')), 'docs/layout.md:'),
        (lambda root: os.remove(os.path.join(root, 'AGENTS.md')), 'not set up yet'),
        (lambda root: _put(root, LAYOUT_PATH, _text(root, LAYOUT_PATH).replace('## Frozen paths\n\n', '## Frozen paths\n\n- `AGENTS.md`\n')),
         'docs/layout.md freezes it'),
    ]
    with _fixture() as base:
        expect(_said(run_start, base, 'factory', yes=True)[0] == 0, 'refusals: no setup')
        for change, says in rows:
            _refused(base, change, says)
    with _env(CODEX_SANDBOX='s'), _fixture() as root:
        expect(_said(run_start, root, yes=True)[0] == 0, 'Codex: no setup')
        before = _state(root)
        rc, out, err = _said(run_mode, root, 'live')
        expect(rc == 1 and _state(root) == before and '/agents/live.md' in err, 'mode under Codex: exit %d, %r' % (rc, err))


def _refused(base, change, says):
    with _copy_of(base) as root:
        change(root)
        before = _state(root)
        rc, out, err = _said(run_mode, root, 'live')
        expect(rc == 1 and out == '' and says in err and _state(root) == before, 'refusal `%s`: exit %d, %r' % (says, rc, err))
        if says in ('edited by hand', 'names the session agent mine, which is not from sdlc'):
            expect(_printed_command(root, err, says) == 0, 'refusal `%s`: the command it names fails: %r' % (says, err))
            expect(_said(run_mode, root, 'live')[0] == 0 and _is_mode(root, 'live', 'sdlc:live'), 'refusal `%s`: the command does not help' % says)
        elif says in ('edited by hand', 'repair the marker lines', 'a newer sdlc wrote', 'it is a symbolic link', 'move the settings out of it first'):
            rc, out, err = _said(run_start, root, 'live', yes=True)
            expect(rc == 1 and says in err and _state(root) == before, 'start, refusal `%s`: exit %d, %r' % (says, rc, err))


def gate_open_work(swaps):
    """A switch names the open tickets and lanes and says what becomes of them."""
    with _swapped(swaps), _fixture() as root:
        expect(_said(run_start, root, 'factory', yes=True)[0] == 0, 'open work: no setup')
        for n, status in ((1, 'ready'), (2, 'claimed'), (3, 'done'), (4, 'dropped'), (5, 'blocked')):
            _put(root, 'docs/tickets/%04d-t%d/handoff.md' % (n, n), '---\nid: T-%04d\ntitle: "Ticket %d"\nstatus: %s\n---\n' % (n, n, status))
        _put(root, 'docs/tickets/.0006-t6/handoff.md', '---\nid: T-0006\ntitle: Closed\nstatus: ready\n---\n')
        _move_git(root, 'add', '-A')
        _move_git(root, 'commit', '-q', '-m', 'x')
        _move_git(root, 'worktree', 'add', '-q', '-b', 'lane/T-0002-b', root + '.wt/T-0002-b')
        _put(root + '.wt/T-0002-b', '.lane.json', json.dumps({'lane': 'T-0002-b', 'branch': 'lane/T-0002-b', 'into': 'main', 'kind': 'solo'}))
        _move_git(root, 'worktree', 'add', '-q', '--detach', root + '.plain')
        for mode, stays in (('live', 'only when you ask for it by name'), ('hybrid', 'takes up a ticket when you ask'), ('factory', 'works on the tickets')):
            rc, out, err = _said(run_mode, root, mode)
            expect(rc == 0 and out.startswith('Open tickets: 3\n  T-0001 Ticket 1\n  T-0002 Ticket 2\n  T-0005 Ticket 5\nOpen lanes: 1\n  T-0002-b\nThey stay as they are.')
                   and stays in out.splitlines()[6], 'open work, mode %s: %r' % (mode, out))
        rc, out, err = _said(run_mode, root, 'factory')
        expect('Open tickets' not in out, 'no switch, yet open work is named: %r' % out)
        for n in (7, 8, 9):
            _put(root, 'docs/tickets/%04d-t%d/handoff.md' % (n, n), '---\nid: T-%04d\ntitle: %s\nstatus: ready\n---\n' % (n, 'word ' * 40))
        rc, out, err = _said(run_mode, root, 'live')
        expect('Open tickets: 6\n' in out and '  and 1 more\nOpen lanes' in out and max(map(len, out.splitlines()[:7])) <= 80, 'many tickets: %r' % out)
        _put(root, 'docs/tickets/0009-t9/handoff.md', b'---\nid: \xff\n---\n')
        rc, out, err = _said(run_mode, root, 'hybrid')
        expect(rc == 0 and out.startswith('Open tickets and lanes could not be listed: '), 'a ticket that cannot be read: exit %d, %r' % (rc, out))


def gate_setup_mode(swaps):
    """setup --init: a mode that does not apply is a failure with the command that helps, and no choice leaves the agent unset."""
    with _swapped(swaps):
        for mode in ('hybrid', 'factory'):
            with _fixture() as root:
                expect(_call(run_setup, root, REAL, init=True, mode=mode)[0] == 0, mode)
                _put(root, SETTINGS_PATH, '{}\n')
                rc, out, err = _call(run_check, root, REAL)
                expect(rc == int(mode == 'hybrid') and 'missing "agent" in ' + SETTINGS_PATH in out
                       and 'missing "agent" for %s mode' % mode in err and _command('mode', mode) in err,
                       'missing %s: exit %d, %s %s' % (mode, rc, out, err))
                expect(_call(run_setup, root, REAL, init=True)[0] == 0 and _is_mode(root, mode, MODES[mode]), 'restore ' + mode)
        for files, first in (({SETTINGS_PATH: '{"agent": "sdlc:hybrid"}\n'}, False), ({SETTINGS_PATH: '{"agent": "sdlc:hybrid"}\n'}, True),
                             ({SETTINGS_PATH: '{"agent": "mine"}\n'}, False), ({SETTINGS_PATH: '{"agent": "mine"}\n'}, True)):
            with _fixture(files) as root:
                if first:
                    expect(_call(run_setup, root, REAL, init=True)[0] == 0, 'no setup')
                before = _state(root)
                rc, out, err = _call(run_setup, root, REAL, init=True, mode='factory')
                expect(rc == 1 and _state(root) == before and 'did not apply' in err, '%s, set up %s: exit %d, %r' % (files, first, rc, err))
                line = re.search(r'python3 (\S*onboard\.py .*)', err)
                expect(line and shlex.split(line.group(1))[1] == ('mode' if first else 'start'), '%s, set up %s: the command: %r' % (files, first, err))
                args = shlex.split(line.group(1))[1:]
                rc, out, err = _script('onboard.py', root, *args, answers='y\n')
                expect(rc == 0 and _is_mode(root, 'factory', 'sdlc:factory'), '%s, set up %s: %s: exit %d, %r' % (files, first, args, rc, err))
        for agent, mode in (('sdlc:live', 'live'), ('sdlc:hybrid', 'hybrid'), ('sdlc:factory', 'factory')):
            with _fixture({SETTINGS_PATH: '{"agent": "%s"}\n' % agent}) as root:
                rc, out, err = _call(run_setup, root, REAL, init=True, mode=mode)
                expect(rc == 0 and _is_mode(root, mode, agent), 'the mode that is set already, %s: exit %d, %r' % (mode, rc, err))
        with _fixture({SETTINGS_PATH: '{'}) as root:
            rc, out, err = _call(run_setup, root, REAL, init=True, mode='live')
            expect(rc == 1 and 'repair %s' % SETTINGS_PATH in err and _files(root) == [SETTINGS_PATH], 'broken settings: exit %d, %r' % (rc, err))
        with _fixture() as root:
            rc, out, err = _call(run_setup, root, REAL, init=True)
            expect(rc == 0 and SETTINGS_PATH not in _files(root) and UNSET_NOTE in _text(root, 'AGENTS.md') and
                   all(_command('start', '--mode', m) in err for m in MODES), 'unasked setup: %s %r' % (_files(root), err))
            before = _state(root)
            expect(_call(run_check, root, REAL)[0] == 0 and _call(run_setup, root, REAL, init=True)[0] == 0 and _state(root) == before,
                   'a second setup chose a mode')
            expect(_call(run_setup, root, REAL, init=True, mode='factory')[0] == 0, 'explicit factory mode')
            _put(root, 'AGENTS.md', _text(root, 'AGENTS.md').replace(END_MARKER, 'Mine.\n' + END_MARKER))
            os.remove(os.path.join(root, *SETTINGS_PATH.split('/')))
            before = _state(root)
            rc, out, err = _call(run_setup, root, REAL, init=True, mode='live')
            expect(rc == 1 and 'edited by hand' in err and _state(root) == before, 'the text cannot follow: exit %d, %r' % (rc, err))
            rc, out, err = _call(run_setup, root, REAL, init=True, mode='live', force=True)
            expect(rc == 0 and _is_mode(root, 'live', 'sdlc:live') and 'no --mode given' not in err, 'with --force: exit %d, %r' % (rc, err))
        with _backend('codex'), _fixture() as root:
            rc, out, err = _call(run_setup, root, REAL, init=True)
            expect(rc == 0 and '/agents/live.md' in err, 'Codex: %r' % err)


def gate_shell(swaps):
    """onboard.sh from start to end, with the answers of a person."""
    with _swapped(swaps):
        with _fixture(OWN_FILES) as root:
            before = _state(root)
            for answers, args, want, asked in (('', (), 1, 1), ('lve\n', (), 1, 2), ('live\n', (), 1, 1), ('live\nn\n', (), 0, 1), ('live', (), 1, 1),
                                               ('\n', (), 1, 1), ('bad\nbad\n', (), 1, 3), ('lve\n-x\nwrong\nlive\ny\n', (), 1, 3), ('', ('hybrid',), 1, 0), ('live\ny\n', ('bogus',), 2, 0)):
                rc, out, err = _script('onboard.sh', root, *args, answers=answers)
                expect(rc == want and out.count('Your answer: ') == asked and 'usage' not in err and _state(root) == before,
                       'onboard.sh %s with %r: exit %d, %r, %r' % (args, answers, rc, out, err))
                if asked:
                    expect(out.count(QUESTION) == 1, 'onboard.sh: expected the question once: %r' % out)
                if not args and answers != 'live\nn\n':
                    expect(all('start --mode ' + m in err for m in MODES), 'missing choices: %s' % err)
                expect(answers != '' or args or 'no answer, so nothing was written' in err, 'onboard.sh, end of input: %r' % err)
                expect(asked < 3 or answers == 'bad\nbad\n' or '"lve" is no mode; the modes are live, hybrid, factory\n' in err and 'no mode after 3 answers' in err, 'onboard.sh, wrong answers: %r' % err)
                expect(answers != 'live' or 'Preview of mode live.' in out, 'onboard.sh, an answer without a line end: %r' % out)
            rc, out, err = _script('onboard.sh', root, answers='lve\nfactory please\nfactory\ny\n')
            expect(rc == 0 and out.count('Your answer: ') == 3 and out.count(QUESTION) == 1 and _is_mode(root, 'factory', 'sdlc:factory'), 'onboard.sh, the third answer: exit %d, %r' % (rc, err))
        with _fixture(OWN_FILES) as root:
            rc, out, err = _script('onboard.sh', os.path.join(root, 'src'), answers=' Live \ny\n')
            expect(rc == 0 and _is_mode(root, 'live', 'sdlc:live'), 'onboard.sh: exit %d, %r' % (rc, err))
            at = [out.find(t) for t in (QUESTION, 'Your answer: ', 'Preview of mode live.', 'Write this? [y/N] ', 'Written: ', 'Check: every', 'Mode: live', 'Start a new session')]
            expect(at == sorted(at) and at[0] == 0 and out.count(QUESTION) == 1, 'onboard.sh: what a person sees is %r' % out)
            rc, out, err = _script('onboard.sh', root)
            expect(rc == 0 and QUESTION not in out and 'Nothing to change.' in out, 'onboard.sh again: exit %d, %r' % (rc, out))
            rc, out, err = _script('onboard.sh', root, 'HYBRID', answers='y\n')
            expect(rc == 0 and QUESTION not in out and _is_mode(root, 'hybrid', 'sdlc:hybrid'), 'onboard.sh hybrid: exit %d, %r' % (rc, err))
            rc, out, err = _script('onboard.py', root, 'mode', 'factory')
            expect(rc == 0 and _is_mode(root, 'factory', 'sdlc:factory'), 'onboard.py mode: exit %d, %r' % (rc, err))
            _put(root, SETTINGS_PATH, '{"agent": "mine"}\n')
            rc, out, err = _script('onboard.py', root, 'mode', 'live', '--replace-agent')
            expect(rc == 0 and _is_mode(root, 'live', 'sdlc:live'), 'onboard.py mode --replace-agent: exit %d, %r' % (rc, err))
        with _fixture(OWN_FILES) as root:
            before = _state(root)
            for flag, says in (('--preview', 'Preview of mode live.'), ('--dry-run', '+++ b/AGENTS.md')):
                rc, out, err = _script('onboard.py', root, 'start', '--mode', 'live', flag)
                expect(rc == 0 and says in out and _state(root) == before, 'onboard.py start %s: exit %d, %r' % (flag, rc, err))
            _put(root, SETTINGS_PATH, '{"agent": "mine"}\n')
            rc, out, err = _script('onboard.py', root, 'start', '--mode', 'live', '--replace-agent', '--yes')
            expect(rc == 0 and _is_mode(root, 'live', 'sdlc:live'), 'onboard.py start --yes: exit %d, %r' % (rc, err))
        with _fixture() as root:
            plain = os.path.join(os.path.dirname(root), 'plain')
            os.mkdir(plain)
            rc, out, err = _script('onboard.sh', plain, answers='live\ny\n')
            expect(rc == 1 and err.count('not a Git work tree') == 1 and not os.listdir(plain), 'onboard.sh outside Git: exit %d, %r' % (rc, err))


def _write_in_turn(root, files, hook=None):
    """Defect variant: one file after the other, and a stop leaves what is written."""
    try:
        for path, old, new in files:
            full = os.path.join(root, *path.split('/'))
            if (_read(full) if os.path.isfile(full) else None) != old:
                raise SetupError('%s changed in the meantime; run this again' % path)
            _write(root, path, new)
            (hook or (lambda step: None))('wrote ' + path)
    except OSError as e:
        raise SetupError('%s; nothing was changed' % e)


def _switch_any_agent(root, mode, replace=False, switch=agent_switch):
    """Defect variant: replaces a session agent that is not from sdlc without a yes."""
    return switch(root, mode, True)


GATES = [
    ('move-state', gate_move_state, _move_state, [
        ('writes without --apply', functools.partial(_move_state, skip=frozenset({'dry'}))),
        ('leaves .gitignore as it is', functools.partial(_move_state, skip=frozenset({'ignore'}))),
    ]),
    ('move-stopped', gate_move_stopped, _move_state, [
        ('finishes a move that stopped', functools.partial(_move_state, skip=frozenset({'unfinished'}))),
        ('carries lines twice', functools.partial(_move_state, skip=frozenset({'twice'}))),
    ]),
    ('move-refusals', gate_move_refusals, _move_state, [
        ('counts its own lane', functools.partial(_move_state, skip=frozenset({'own-lane'}))),
    ]),
    ('settings', gate_settings, REAL, [
        ('adds the settings block again', REAL._replace(ticket_root=_ticket_root_always)),
        ('overwrites a block with the settings inside', REAL._replace(rows=_swap_rows(ROWS, 4, 6))),
    ]),
    ('migrate-context', gate_migrate_context, _migrate, [
        ('writes without --apply', functools.partial(_migrate, dry_writes=True)),
        ('skips the hash check', functools.partial(_migrate, check_hash=False)),
        ('skips the link check', functools.partial(_migrate, check_links=False)),
        ('removes after a failed verify', functools.partial(_migrate, stop_on_mismatch=False)),
        ('declares before moving the folders', functools.partial(_migrate, declare_first=True)),
        ('drops an sdlc-lite block', functools.partial(_migrate, foreign=False)),
        ('deletes a CLAUDE.md that holds other text', functools.partial(_migrate, stub_only=False)),
        ('skips the declaration when nothing is left to move', functools.partial(_migrate, tail_always=False)),
        ('leaves the root block v1', functools.partial(_migrate, refresh=False)),
        ('migrates a work record and a report evidence folder', functools.partial(_migrate, write_once=False)),
    ]),
    ('migrate-typed', gate_migrate_typed, _migrate, [
        ('removes the forwarder without verifying the carry', functools.partial(_migrate, check_carry=False)),
        ('carries a text an earlier move carried', functools.partial(_migrate, known=False)),
        ('skips a report evidence folder --path names', functools.partial(_migrate, named_evidence=False)),
        ('leaves a blank line where a Contents block stood', functools.partial(_migrate, trim=False)),
        ('skips an evidence pair without naming the command', functools.partial(_migrate, name_evidence=False)),
    ]),
    ('migrate-topics', gate_migrate_topics, _migrate, [
        ('leaves the .sdlc/work and .sdlc/notes pairs', functools.partial(_migrate, topics=False)),
    ]),
    ('migrate-settings', gate_migrate_settings, _migrate, [
        ('takes a settings block for no settings', _migrate_config_only),
    ]),
    ('migrate-edited-root', gate_migrate_edited_root, _migrate, [
        ('applies past an edited root block', functools.partial(_migrate, edited_root=False)),
    ]),
    ('migrate-claude-link', gate_migrate_claude_link, _migrate, [
        ('leaves a symlinked CLAUDE.md dangling', functools.partial(_migrate, follow_links=False)),
    ]),
    ('migrate-kept-report', gate_migrate_kept_report, _migrate, [
        ('keeps a CLAUDE.md without reporting it', functools.partial(_migrate, report_kept=False)),
    ]),
    ('legacy-hint', gate_legacy_hint, REAL, [
        ('prints no hint', REAL._replace(hint=lambda root: [])),
        ('prints the hint in a declared repo', REAL._replace(hint=lambda root: [LEGACY_HINT])),
    ]),
    ('ticket-root', gate_ticket_root, REAL, [
        ('never records the line', REAL._replace(ticket_root=_ticket_root_never)),
        ('records the line in an existing repo', REAL._replace(ticket_root=_ticket_root_always)),
        ('records the old ticket_root: tickets default', REAL._replace(ticket_root=_ticket_root_old_default)),
    ]),
    ('block-paths', gate_block_paths, REAL, [
        ('renders the default lane and ticket roots everywhere', REAL._replace(render=_render_default_paths)),
        ('renders the .sdlc/ lines with no .sdlc/ folder', REAL._replace(render=_render_sdlc_always)),
    ]),
    ('entry-resolver', gate_entry_resolver, resolve_entries, [
        ('skips the CLAUDE.md import rule', functools.partial(resolve_entries, check_import=False)),
        ('skips the link rule', functools.partial(resolve_entries, check_links=False)),
        ('ignores CONTEXT.md', functools.partial(resolve_entries, contracts=False)),
    ]),
    ('layout-parsing', gate_layout_parsing, parse_layout, [
        ('skips the list-line form rule', functools.partial(_parse_layout, skip=frozenset({'form'}))),
        ('skips the duplicate heading rule', functools.partial(_parse_layout, skip=frozenset({'duplicate-heading'}))),
        ('skips the duplicate home rule', functools.partial(_parse_layout, skip=frozenset({'duplicate-home'}))),
    ]),
    ('layout-sections', gate_layout_sections, parse_layout, [
        ('skips the unknown kind rule', functools.partial(_parse_layout, skip=frozenset({'kind-unknown'}))),
        ('skips the home cross-check', functools.partial(_parse_layout, skip=frozenset({'kinds-home'}))),
        ('skips the table form rules', functools.partial(_parse_layout, skip=frozenset({'kinds-form'}))),
        ('skips the duplicate row rule', functools.partial(_parse_layout, skip=frozenset({'kinds-duplicate'}))),
        ('skips the Decide form rules', functools.partial(_parse_layout, skip=frozenset({'decide-form'}))),
        ('skips the Legacy form rule', functools.partial(_parse_layout, skip=frozenset({'legacy-form'}))),
        ('skips the Levels form rule', functools.partial(_parse_layout, skip=frozenset({'levels-form'}))),
        ('skips the Caps form rule', functools.partial(_parse_layout, skip=frozenset({'caps-form'}))),
        ('skips the duplicate heading rule', functools.partial(_parse_layout, skip=frozenset({'duplicate-heading'}))),
        ('skips the Folder contracts form rule', functools.partial(_parse_layout, skip=frozenset({'contracts-form'}))),
    ]),
    ('layout-other-tree', gate_layout_other_tree, functools.partial(_parse_layout, docs=False), [
        ('skips the table form rules', functools.partial(_parse_layout, skip=frozenset({'kinds-form'}), docs=False)),
    ]),
    ('import-detection', gate_import_detection, has_import, [
        ('skips the code fence rule', functools.partial(_has_import, fences=False)),
    ]),
    ('digest', gate_digest, digest, [
        ('hashes without normalizing line endings', _digest_raw),
        ('returns a 16-character prefix', _digest_prefix(16)),
    ]),
    ('create', gate_create, REAL, [
        ('writes before checking every path', REAL._replace(preflight=False)),
        ('creates files without starter text', REAL._replace(render=_render_without_starter)),
        ('renders the v2 set in a typed repo', REAL._replace(render=lambda model: render_templates(model._replace(typed=False)))),
    ]),
    ('create-v2', gate_create_v2, REAL, [
        ('creates files without starter text', REAL._replace(render=_render_without_starter)),
        ('renders the typed set in a v2 repo', REAL._replace(render=lambda model: render_templates(model._replace(typed=True)))),
    ]),
    ('routes', gate_routes, REAL, [
        ('declares only files on disk', REAL._replace(routes=lambda root, planned=(): render_routes(root))),
        ('declares the per-checkout folders', REAL._replace(routes=_render_routes_unfiltered)),
        ('declares the nested folders', REAL._replace(routes=_render_routes_nested)),
        ('overwrites a routes block edited by hand', REAL._replace(routes_edited=lambda lines, at: False)),
    ]),
    ('nested-entries', gate_nested_entries, REAL, [
        ('creates no entry for a home or a topic under a home', REAL._replace(render=_render_without_nested)),
        ('creates an entry for a home with one document', REAL._replace(render=_render_nested_for_every_home)),
        ('links the entry of a frozen home', REAL._replace(render=_render_linking_frozen_entries)),
    ]),
    ('context-contract', gate_context_contract, REAL, [
        ('plans the pair beside a CONTEXT.md', REAL._replace(contracts=False)),
        ('links AGENTS.md where a CONTEXT.md is the entry', REAL._replace(render=_render_ignoring_contracts)),
    ]),
    ('legacy-bytes', gate_legacy_bytes, REAL, [
        ('renders the v2 set in an undeclared repo',
         REAL._replace(render=lambda model: render_templates(model._replace(declared=True)))),
        ('stamps the v1 set v2', REAL._replace(wrap=lambda block, version=TEMPLATE_VERSION: wrap_block(block, CONTRACT_VERSION))),
        ('reads a missing layout as declared in a v1 repo', REAL._replace(legacy=lambda root: False)),
    ]),
    ('legacy-docs-contract', gate_legacy_docs_contract, REAL, [
        ('restamps the root block v2 in an undeclared repo', REAL._replace(render=_render_v2_root_undeclared)),
    ]),
    ('folder-contracts', gate_folder_contracts, REAL, [
        ('renders the v1 set in a declared repo',
         REAL._replace(render=lambda model: render_templates(model._replace(declared=False)))),
        ('writes a stub beside each CONTEXT.md', REAL._replace(render=_render_stub_beside_contracts)),
        ('gives a hub folder the working shape', REAL._replace(render=_render_working_everywhere)),
        ('links folder entries as AGENTS.md', REAL._replace(render=_render_agents_links)),
        ('links a home\'s README.md in place of its CONTEXT.md', REAL._replace(render=_render_home_readme_links)),
        ('links a frozen home\'s CONTEXT.md that setup never writes',
         REAL._replace(render=lambda model: render_templates(model._replace(kept=frozenset())))),
    ]),
    ('size-targets', gate_size_targets, _size_note, [
        ('holds docs/CONTEXT.md to the nested target', functools.partial(_size_note, tops=('docs/AGENTS.md',))),
        ('counts the routes block toward the root target', functools.partial(_size_note, skip_routes=False)),
    ]),
    ('preserve', gate_preserve, REAL, [
        ('template variant writes outside the markers', REAL._replace(wrap=_wrap_writing_outside)),
    ]),
    ('idempotence', gate_idempotence, REAL, [
        ('template variant embeds a run counter', REAL._replace(render=_render_with_run_counter())),
        ('calls a v2 block newer', REAL._replace(rows=((1, _row_missing), (2, _row_malformed), (3, _row_newer_than_v1))
                                                 + ROWS[3:])),
    ]),
    ('refresh-only', gate_refresh_only, REAL, [
        ('writes every change without --init', REAL._replace(refresh=_refresh_everything)),
    ]),
    ('row-order', gate_row_order, REAL, [
        ('rows 4 and 6 swapped', REAL._replace(rows=_swap_rows(ROWS, 4, 6))),
    ]),
    ('malformed-markers', gate_malformed_markers, REAL, [
        ('treats a start marker with no end as no block',
         REAL._replace(find_block=functools.partial(_find_block, unclosed=False))),
        ('skips the code fence rule', REAL._replace(find_block=functools.partial(_find_block, fences=False))),
    ]),
    ('lane-text', gate_lane_text, REAL, [
        ('template still routes to the chain', REAL._replace(render=_render_old_route)),
        ('treats a stale block as current', REAL._replace(labels=_relabel(6, 'current'))),
    ]),
    ('session-mode', gate_session_mode, REAL, [
        ('ignores the session mode', REAL._replace(render=_render_factory_always)),
        ('renders live for factory', REAL._replace(render=_render_live_for_factory)),
        ('labels a stale block current', REAL._replace(labels=_relabel(6, 'current'))),
    ]),
    ('talk-block', gate_talk_block, REAL, [
        ('renders the v4 root block', REAL._replace(render=_render_without_talk)),
        ('labels a stale block current', REAL._replace(labels=_relabel(6, 'current'))),
        ('rows 4 and 6 swapped', REAL._replace(rows=_swap_rows(ROWS, 4, 6))),
    ]),
    ('layout-variant', gate_layout_variant, REAL, [
        ('renders the topics text for a flat repo', REAL._replace(render=_render_topics_always)),
        ('renders the flat text for a topics repo', REAL._replace(render=_render_flat_always)),
    ]),
    ('route-warning', gate_route_warning, route_warnings, [
        ('prints no route warning', lambda root: []),
        ('names AGENTS.md for any file', _route_warnings_naming_agents),
    ]),
    ('agent-setting', gate_agent_setting, REAL, [
        ('replaces the settings file', REAL._replace(settings=functools.partial(settings_change, declare=_declare_only))),
        ('overwrites an existing agent', REAL._replace(settings=_settings_overwriting)),
        ('ignores --local', REAL._replace(settings=lambda root, local=False, mode=None: settings_change(root, mode=mode))),
        ('ignores --mode', REAL._replace(settings=lambda root, local=False, mode=None: settings_change(root, local))),
        ('labels a hybrid agent other', REAL._replace(settings=_settings_only_factory_current)),
        ('labels another agent current', REAL._replace(settings=_settings_relabel('other', 'current'))),
    ]),
    ('remove', gate_remove, run_remove, [
        ('strips a file with an unbalanced marker', functools.partial(_remove, strip=_strip_any_marker)),
        ('writes without --yes', functools.partial(_remove, write_dry=True)),
        ('keeps the blank line before the routes block', functools.partial(
            _remove, strip=functools.partial(_strip_blocks, separator=False))),
        ('never deletes a file left empty', functools.partial(_remove, delete=False)),
        ('strips a hand-edited block without --force', functools.partial(
            _remove, strip=functools.partial(_strip_blocks, check_hash=False))),
    ]),
    ('ask', gate_ask, {}, [
        ('asks although an agent is set', {'settings_change': lambda root, local=False, mode=None: Change(SETTINGS_PATH, None, 'create', 'missing', None, '', [])}),
        ('does not know Codex', {'_codex': lambda: False}),
    ]),
    ('suggest', gate_suggest, {}, [
        ('suggests live whatever is there', {'SUGGESTIONS': SUGGESTIONS[-1:]}),
        ('knows no tickets', {'_has_tickets': lambda root: False}),
        ('counts every author of all time', {'RECENT_DAYS': 99999}),
    ]),
    ('light', gate_light, {}, [
        ('writes all files', {'_light': lambda root, mode, impl: False}),
        ('is light for every live repository', {'_light': lambda root, mode, impl: mode == 'live'}),
    ]),
    ('grow', gate_grow, {}, [
        ('stays light with another mode', {'_light': lambda root, mode, impl: roots.light(root)}),
    ]),
    ('start', gate_start, {}, [
        ('leaves half a setup', {'_write_together': _write_in_turn}),
        ('replaces a foreign agent', {'agent_switch': _switch_any_agent}),
        ('shows every changed file', {'PREVIEW_FILES': 99}),
    ]),
    ('mode-worktrees', gate_mode_worktrees, None, [
        ('allows lane', 'lane'),
        ('allows plain', 'plain'),
        ('allows bare', 'bare'),
    ]),
    ('bare-mode', gate_bare_mode, None, [
        ('uses the wrong worktree', 'wrong'),
        ('accepts a lane HEAD', 'lane'),
        ('accepts a detached HEAD', 'detached'),
        ('accepts an absent checkout', 'absent'),
    ]),
    ('mode-switch', gate_mode_switch, {}, [
        ('leaves half a switch', {'_write_together': _write_in_turn}),
        ('replaces a foreign agent', {'agent_switch': _switch_any_agent}),
        ('changes the setting without its text', {'_block_follows': lambda root, impl, todo, changes, mode: None}),
    ]),
    ('open-work', gate_open_work, {}, [('names no open work', {'_open_work': lambda root, mode: []})]),
    ('setup-mode', gate_setup_mode, {}, [('a mode that did not apply is no failure', {'_mode_unapplied': lambda root, agent, mode: ''})]),
    ('shell', gate_shell, {}, [('names no question', {'QUESTION': 'no such text'})]),
    ('check-mode', gate_check_mode, REAL, [
        ('labels an edited block current', REAL._replace(labels=_relabel(4, 'current'))),
        ('labels a stale block current', REAL._replace(labels=_relabel(6, 'current'))),
    ]),
]

# Variables that would point the fixtures' git commands at another repository.
GIT_LOCATION_ENV = ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_OBJECT_DIRECTORY',
                    'GIT_ALTERNATE_OBJECT_DIRECTORIES', 'GIT_COMMON_DIR', 'GIT_NAMESPACE', 'GIT_PREFIX')


def selftest(names=None):
    saved = dict((k, os.environ.pop(k)) for k in GIT_LOCATION_ENV + ('SDLC_BACKEND', 'CODEX_THREAD_ID', 'CODEX_SANDBOX') if k in os.environ)
    try:
        # No sample hooks to create and copy in each throwaway repository.
        with _env(GIT_TEMPLATE_DIR=''):
            return _selftest(names)
    finally:
        os.environ.update(saved)


def _selftest_options(parser):
    """main() must not name GATES itself: settings_check.py reads what only a selftest uses as test code."""
    parser.add_argument('--gate', action='append', choices=[row[0] for row in GATES], metavar='NAME',
                        help='run only the named gate (repeatable, default: all)')


def _run_gate(gate, impl):
    """Remember only the fixed locations of a fixture's checkout and Git directories
    and whether it is bare. Each fixture has its own absolute path for its lifetime.
    Read settings, tracked files, refs and worktree membership afresh on every call.
    A negative variant gets a fresh cache too."""
    import tickets
    import wtroot
    git, base = wtroot._git, tickets.file_base
    locations = functools.lru_cache(None)(git)

    def lookup(cwd, *args):
        if args in (('rev-parse', '--path-format=absolute', '--git-common-dir'),
                    ('rev-parse', '--absolute-git-dir'), ('config', '--bool', 'core.bare')):
            return locations(cwd, *args)
        return git(cwd, *args)

    try:
        wtroot._git = lookup
        tickets.file_base = functools.lru_cache(None)(base)
        gate(impl)
    finally:
        wtroot._git, tickets.file_base = git, base


def _selftest(names=None):
    failed = 0
    for name, gate, real, defects in GATES:
        if names and name not in names:
            continue
        problems = []
        try:
            _run_gate(gate, real)
        except GateFailure as e:
            problems.append('positive failed: %s' % e)
        except Exception as e:  # noqa: BLE001 - a crash is a failure, reported by type
            problems.append('positive crashed: %s: %s' % (type(e).__name__, e))
        for label, variant in defects:
            try:
                _run_gate(gate, variant)
            except GateFailure:
                continue
            except Exception as e:  # noqa: BLE001 - a crash is not a rejection
                problems.append('negative (%s) crashed: %s: %s' % (label, type(e).__name__, e))
                continue
            problems.append('negative (%s) was not rejected' % label)
        if problems:
            failed += 1
            print('gate %s: FAIL %s' % (name, '; '.join(problems)))
        else:
            print('gate %s: positive ok, negative ok' % name)
    return 1 if failed else 0


# ---------------------------------------------------------------- command line

def _mode_name(text):
    return text.strip().lower()


def main(argv=None):
    ap = argparse.ArgumentParser(prog='onboard.py', description=__doc__.split('\n', 1)[0])
    sub = ap.add_subparsers(dest='cmd')
    sub.required = True
    sp = sub.add_parser('setup', help='create or update the managed files')
    sp.add_argument('--dry-run', action='store_true', help='print the diff of every change and write nothing')
    sp.add_argument('--force', action='store_true', help='replace a managed block or the routes block edited by hand')
    sp.add_argument('--init', action='store_true',
                    help='also create missing entry files and docs/layout.md and append a block to an unmanaged file '
                         '(without it, setup refreshes existing managed blocks only)')
    sp.add_argument('--local', action='store_true',
                    help='with --init, declare the chosen agent in .claude/settings.local.json (personal) '
                         'instead of .claude/settings.json (shared)')
    sp.add_argument('--mode', choices=sorted(MODES),
                    help='with --init, the session agent to declare: factory (sdlc:factory), '
                         'hybrid (sdlc:hybrid) or live (sdlc:live). Without it, keep the existing choice')
    sp.add_argument('--yes', action='store_true', help='write without asking (an interactive run asks once after the diff)')
    kp = sub.add_parser('ask', help='print the question about the three modes; exit 3 when there is nothing to ask')
    kp.add_argument('--git-init', action='store_true', help='make this folder a Git repository first, when it is none')
    bp = sub.add_parser('start', help='set the repository up in one run: files, settings, session agent and check')
    bp.add_argument('--mode', type=_mode_name, metavar='{%s}' % ','.join(sorted(MODES)), help='how you want to work')
    how = bp.add_mutually_exclusive_group()
    how.add_argument('--preview', action='store_true', help='print a short preview and write nothing')
    how.add_argument('--dry-run', action='store_true', help='print the diff of every change and write nothing')
    how.add_argument('--yes', action='store_true', help='write without asking')
    op = sub.add_parser('mode', help='switch to another mode: the session agent and its text in AGENTS.md')
    op.add_argument('mode', type=_mode_name, choices=sorted(MODES))
    for p in (bp, op):
        p.add_argument('--replace-agent', action='store_true', help='also replace a session agent that is not from sdlc')
    sub.add_parser('check', help='report the state of every managed file and write nothing')
    mp = sub.add_parser('migrate-context', help='move the docs/ and .sdlc/ entry pairs to the typed folder files (a dry '
                                                'run unless --apply)')
    mode = mp.add_mutually_exclusive_group()
    mode.add_argument('--dry-run', action='store_true', help='print the plan per folder and write nothing (the default)')
    mode.add_argument('--apply', action='store_true',
                      help='copy, verify and remove per folder, then declare the typed folder files in docs/layout.md')
    mp.add_argument('--rewrite-refs', action='store_true',
                    help='rewrite referrers of the removed paths in Markdown, outside managed blocks and the '
                         'write-once set')
    mp.add_argument('--path', action='append', default=[], metavar='PATH',
                    help='also migrate this frozen folder contract or report evidence folder, such as '
                         'docs/reports/AGENTS.md (repeatable)')
    rp = sub.add_parser('remove', help='take out the sdlc managed blocks and the routes block setup added (a dry run '
                                       'unless --yes)')
    rp.add_argument('--yes', action='store_true', help='write: strip the blocks and delete the files left empty')
    rp.add_argument('--force', action='store_true', help='also strip a block edited by hand')
    vp = sub.add_parser('move-state', help='move the project out of the tracked .sdlc/ folder (a dry run unless --apply)')
    mode = vp.add_mutually_exclusive_group()
    mode.add_argument('--apply', action='store_true', help='write the moves; a run that stopped is started again')
    mode.add_argument('--finish', action='store_true', help='remove the one-line .sdlc/config, once every machine runs sdlc %s or later' % MOVE_MIN)
    test = sub.add_parser('selftest', help='run the gates on temp fixtures')
    _selftest_options(test)
    args = ap.parse_args(argv)
    if args.cmd == 'selftest':
        return selftest(args.gate)
    for stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(AttributeError, ValueError):
            stream.reconfigure(encoding='utf-8', errors='surrogateescape')
    if args.cmd == 'check':
        from lane_shared import check_git_version, LaneError
        try:
            check_git_version()
        except LaneError as e:
            print(f'onboard.py check: {e}', file=sys.stderr)
            return 1
    root = repo_root()
    if root is None and args.cmd == 'ask' and args.git_init:
        with contextlib.suppress(OSError):  # no git: the line below says it
            subprocess.run(['git', 'init', '-q'], check=False)
        root = repo_root()
    if root is None and args.cmd in ('mode', 'start'):
        import wtroot
        if wtroot.bare_parent() is not None:
            root = os.getcwd()  # _require_main directs the user to the default branch's checkout
    if root is None:
        print('onboard.py %s: not a Git work tree; run it inside the repository' % args.cmd, file=sys.stderr)
        return 1
    if args.cmd in ('migrate-context', 'move-state') and roots.light(root):
        print('light setup: there is nothing to move')
        return 0
    if args.cmd == 'setup':
        if not args.dry_run and not args.yes and sys.stdin.isatty():
            rc = run_setup(root, dry_run=True, force=args.force, init=args.init, local=args.local, mode=args.mode)
            if rc:
                return rc
            if input('Write these changes? [y/N] ').strip().lower() not in ('y', 'yes'):
                print('nothing written')
                return 0
        return run_setup(root, dry_run=args.dry_run, force=args.force, init=args.init, local=args.local, mode=args.mode)
    if args.cmd == 'ask':
        return run_ask(root)
    if args.cmd == 'start':
        return run_start(root, args.mode, args.replace_agent, args.preview, args.dry_run, args.yes)
    if args.cmd == 'mode':
        return run_mode(root, args.mode, args.replace_agent)
    if args.cmd == 'remove':
        return run_remove(root, yes=args.yes, force=args.force)
    if args.cmd == 'move-state':
        return run_move_state(root, apply=args.apply, finish=args.finish)
    if args.cmd == 'migrate-context':
        return run_migrate(root, apply=args.apply, rewrite_refs=args.rewrite_refs, paths=args.path)
    return run_check(root)


if __name__ == '__main__':
    sys.exit(main())
