#!/usr/bin/env python3
"""One resolver for every root path of an SDLC repo: state, config, runtime, messages, router, templates,
work, tickets, roadmap, notes, tasks, archive, evals, proposals and the fleet registry (T-0621).

Usage: roots.py paths [--root DIR]   print `key<TAB>path` for each Roots field (default --root .sdlc)
       roots.py split-notes [--root DIR] [--apply]   preview or move notes into monthly files with writers idle
       roots.py state-of PATH        print the state root that owns PATH (state_of), or an empty line: the way for a shell script
       roots.py make PATH            make the folder PATH as make() does: the way for a shell script
       roots.py selftest             prove the resolver on throwaway fixtures

Every script and hook gets the project settings here (T-1336): read_config(state) is their text, settings_path(state) the file they
are in, write_config and copy_config change and copy them. settings_check.py fails a script or hook that builds the path itself.

The settings are in one of two places (T-1337). The block is the lines between SETTINGS_START and SETTINGS_END in the AGENTS.md
beside .sdlc, in the top folder of the repository: an AGENTS.md in a folder below never counts. Without a block they are in
<state>/config. The block is read strictly: a missing or second marker, an unknown key (KEYS), a value its reader cannot use, or
settings in both places raise Broken, which names the line, so a mistake stops a command instead of switching a protection off. Only
`plugin_min:` may be in <state>/config beside a block, for plugin versions that do not know the block. A marker counts wherever it
is the whole line, in a code fence too: a fence left open above the block must not hide it. <state>/config is read as ever, with a
key nobody knows ignored.

The state root holds nothing for git when local_state(state) (T-1338): the settings are in the block and set a work_root, in a project
with typed folder files. Then the
guidance files, by-hand.md and gate-ledger.jsonl are not in it, and make(path), through which every writer makes its folder there,
gives it a .gitignore with `*`. The folder may be missing, so a script that asks whether a project uses SDLC calls in_use(state).

The state root (<top>/.sdlc) may hold `config`. The opt-in `work_root: <path>` line moves the tracked work records
(ticket and task folders, ROADMAP.md, NOTES.md, archive/, evals/, proposals/, fleet.json) to <top>/<path>;
config, _templates, runtime, messages and the router stay in the state root. The router is <state>/AGENTS.md, or
<state>/CONTEXT.md when <top>/docs/layout.md declares `## Folder contracts` with `- CONTEXT.md` (T-0925; AGENTS.md
then forwards to it). Blank and # comment lines are
ignored and a missing config is no line. With no work_root line every path is the one tickets.layout_paths
gave before T-0621 (flat, `ticket_root: tickets`, and `layout: topics`), plus evals/, proposals/ and
fleet.json under the state root.

Fail refuses, before anything is read or written: an empty work_root, `.`, an absolute path, any `..`, a path
under the state root, two different values, work_root beside `ticket_root: tickets` or `layout: topics`, and
the ticket_root and layout values tickets.py always refused. The singleton names are Roots.roadmap.name and
Roots.notes.name; compare against those, never a literal.

Stdlib only, Python 3.9, no import side effects.
"""
import collections
import datetime
import os
import pathlib
import posixpath
import re
import shutil
import sys
import tempfile

TICKET_ROOT_RE = re.compile(r'\s*ticket_root\s*:\s*(\S+)\s*(?:#.*)?')
LAYOUT_RE = re.compile(r'\s*layout\s*:\s*(\S+)\s*(?:#.*)?')
WORK_ROOT_RE = re.compile(r'\s*work_root\s*:\s*([^#]*?)\s*(?:#.*)?')
ROADMAP = 'ROADMAP.md'  # the work-root singletons (T-0620): UPPERCASE, ticket folders are the children
NOTES = 'NOTES.md'
LAYOUT_PATH = 'docs/layout.md'  # onboard.LAYOUT_PATH: the file that declares folder contracts
CONTRACT = 'CONTEXT.md'  # onboard.CONTRACT: the full ICM folder contract
FOLDER_CONTRACTS_RE = re.compile(r'^##[ \t]+Folder contracts[ \t]*$')
TYPED_FILES = ('CONTEXT.md', 'INDEX.md', 'INSTRUCTIONS.md', 'CONTRIBUTING.md')  # T-0996: the typed folder files
TYPED_SECTION_RE = re.compile(r'^##[ \t]+Typed folder files[ \t]*$')

Config = collections.namedtuple('Config', 'work_root ticket_root layout')  # each a tuple of (value, line)
Roots = collections.namedtuple('Roots', 'top state config templates runtime messages router work layout tickets '
                                        'nested roadmap notes tasks archive evals proposals fleet')


class Fail(Exception):
    """A refusal: the message goes to stderr and the command exits 1. Never a traceback. tickets.Fail is this."""


class Broken(Fail):
    """The settings block cannot be used; the message is `<file>:<line>: <reason>`. Never to be read as "no settings"."""


class UnknownSetting(Broken):
    """Retain the minimum for callers checking a specific plugin or host."""

    def __init__(self, location, key, block, config, file):
        import plugin_min
        super().__init__(location, key, plugin_min.unknown_minimum(block, config, file))

    def __str__(self):
        import plugin_min
        return plugin_min.unknown_setting(*self.args)


AGENTS = 'AGENTS.md'
SETTINGS_START = '<!-- sdlc:settings:start -->'
SETTINGS_END = '<!-- sdlc:settings:end -->'
SETTINGS_MARK = re.compile(r'<!--\s*sdlc:settings\b')  # also a marker with a typing mistake, which must not pass for text
PLUGIN_MIN_RE = re.compile(r'\s*plugin_min\s*:.*')


def _inside(value, name=False):
    """True when value lists paths inside the repository, after the name of an `area:` when name is set."""
    globs = re.split(r'[\s,]+', value.strip(' \t,'))
    if name:
        first, *globs = globs
        globs = globs[1:] if globs[:1] == ['alone'] else globs
        if first == 'alone' or not re.fullmatch(r'[\w-]+', first) or not globs:
            return False
    return '#' not in value and all(not g.startswith('/') and '..' not in g.split('/')
                                    and posixpath.normpath(g).split('/')[0] not in ('.', '.git') for g in globs)


def _ports(value):
    m = re.fullmatch(r'(\d+)\s*-\s*(\d+)', value)
    return bool(m) and int(m.group(1)) <= int(m.group(2))


# Each key of the settings block, and what its reader takes as a value: a pattern for the whole of it, or a function. A reader that
# leaves out a trailing `# comment` has NOTE in its pattern; the others take the `#` as part of the value, so it is refused here,
# except in a command. settings_check.py finds a key that a reader knows and this table does not.
NOTE = r'\s*(?:#.*)?'
WORD, LIST = r'[^\s#]\S*' + NOTE, r'[^\s#][^#]*(?:#.*)?'
PLAIN, COMMAND, NUMBER, SWITCH = r'[^\s#][^#]*', r'\S.*', r'\d+(?:\.\d+)?', 'on|off'
KEYS = {
    'work_root': LIST, 'ticket_root': 'tickets' + NOTE, 'layout': '(?:flat|topics)' + NOTE,
    'ticket_folders': 'numbered' + NOTE, 'ticket_store': '(?:github|files)' + NOTE,
    'ticket_repo': r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+' + NOTE, 'issue_labels': f'(?:{SWITCH}){NOTE}', 'claim_days': r'\d+' + NOTE,
    'tickets_cmd': COMMAND, 'areas': LIST, 'citation_skip': LIST, 'rewrite_skip': LIST, 'top_level_allow': LIST,
    'external_branch': WORD, 'hash_bound': LIST, 'merge_union': LIST, 'merge_union_gate': LIST, 'light_scope': LIST,
    'merge_gate': 'light' + NOTE, 'profile': '(?:inner-loop|default)' + NOTE, 'local_gate': LIST, 'full_gate': LIST,
    'pre_verify_role': r'[a-z][a-z-]*\s+L\d' + NOTE, 'pre_verify_paths': LIST, 'risky_paths': LIST,
    'changelog': 'fragments' + NOTE, 'report_target': WORD, 'verifier_scope': 'diff' + NOTE, 'tests_gate': 'pilot' + NOTE,
    'gate_receipts': f'(?:{SWITCH}){NOTE}', 'plugin_min': r'\d+(?:\.\d+)*' + NOTE,
    'worktree_root': PLAIN, 'lanes_root': PLAIN, 'lane_into': r'[^\s#]+', 'lane_setup': COMMAND, 'lane_ports': _ports,
    'lane_stale_days': NUMBER, 'lane_min_age_hours': NUMBER, 'lane_keep': PLAIN, 'lane_names': PLAIN, 'lane_sweep': SWITCH,
    'land_gate': COMMAND, 'gate_files': PLAIN, 'gate_prompts': _inside, 'factory': r'[^\s#]+', 'lane_landing': 'local', 'lane_generated': PLAIN,
    'lane_regenerate': COMMAND, 'lane_after_land': COMMAND, 'lane_disposable': PLAIN, 'standalone_prefix': r'[^\s#]+',
    'write_areas': SWITCH, 'max_writers': r'0*[1-9]\d*', 'shared_paths': _inside, 'area': lambda v: _inside(v, name=True),
    **{'report.' + k: NUMBER for k in (  # report.THRESHOLDS
        'late_failure_ratio', 'late_failure_min_minutes', 'trivial_failure_minutes', 'rework_rounds', 'peak_context_pct',
        'context_window_tokens', 'compactions', 're_reads', 'read_to_use', 'exploration', 'workaround_chain', 'retries',
        'noisy_output_tokens', 'stall_minutes', 'gate_wait_minutes')},
}


def parse(config_text):
    """Config(work_root, ticket_root, layout) from a config file's text (None is no file): each field is the
    tuple of (value, stripped line) for its lines, in file order. Blank and # comment lines are ignored."""
    work, troot, layout = [], [], []
    for line in (config_text or '').splitlines():
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        for regex, out in ((WORK_ROOT_RE, work), (TICKET_ROOT_RE, troot), (LAYOUT_RE, layout)):
            m = regex.fullmatch(line)
            if m:
                out.append((m.group(1), line.strip()))
    return Config(tuple(work), tuple(troot), tuple(layout))


def contract_line_name(line):
    """The file name a `## Folder contracts` list line names (bullet and backticks stripped), or None when the
    line is no list line. The one line-level reader: onboard's layout parser reads its list lines through it."""
    if line.lstrip()[:1] not in ('-', '*', '+'):
        return None
    return line.strip().strip('-*+ \t').strip('`')


def contracts_declared_text(text):
    """True when layout text declares the full ICM form (T-0922, T-0925, T-0932): a `## Folder contracts` section
    listing `- CONTEXT.md` (backticks allowed). The one text-level reader: contracts_declared reads a file through
    it and onboard's layout parser reads the declaration from it, so the two cannot drift."""
    section = False
    for line in text.splitlines():
        if line.startswith('#'):
            section = bool(FOLDER_CONTRACTS_RE.fullmatch(line.rstrip()))
        elif section and contract_line_name(line) == CONTRACT:
            return True
    return False


LIGHT = 'This is the light setup: the ticket folder and the guidance files in `docs/` are not made yet.'


def light(top):
    """True when the project at top has the light setup of live mode (T-1401): its root AGENTS.md has the line LIGHT, and docs/layout.md is
    not there. The layout that onboard.py makes with the first ticket declares typed folder files, so contracts_declared and typed_declared
    are True before it is there."""
    agents = pathlib.Path(top) / AGENTS
    return (not (pathlib.Path(top) / LAYOUT_PATH).is_file() and agents.is_file()
            and LIGHT in agents.read_text(encoding='utf-8', errors='replace').splitlines())


def contracts_declared(top):
    """True when <top>/docs/layout.md declares the full ICM form (T-0922, T-0925): contracts_declared_text of the
    file. False when the file is missing, so an undeclared repo keeps the legacy AGENTS.md and CLAUDE.md pair.
    tickets.folder_contracts_declared reads through this."""
    path = pathlib.Path(top) / LAYOUT_PATH
    if not path.is_file():
        return light(top)
    return contracts_declared_text(path.read_text(encoding='utf-8', errors='replace'))


def typed_declared_text(text):
    """True when layout text declares typed folder files (T-0996): contracts_declared_text holds and a
    `## Typed folder files` section lists all three of INDEX.md, INSTRUCTIONS.md and CONTRIBUTING.md (backticks
    allowed, read with contract_line_name)."""
    if not contracts_declared_text(text):
        return False
    section, names = False, set()
    for line in text.splitlines():
        if line.startswith('#'):
            section = bool(TYPED_SECTION_RE.fullmatch(line.rstrip()))
        elif section:
            name = contract_line_name(line)
            if name:
                names.add(name)
    return set(TYPED_FILES[1:]) <= names


def typed_declared(top):
    """True when <top>/docs/layout.md declares typed folder files: typed_declared_text of the file; False when
    the file is missing."""
    path = pathlib.Path(top) / LAYOUT_PATH
    if not path.is_file():
        return light(top)
    return typed_declared_text(path.read_text(encoding='utf-8', errors='replace'))


def router_target(top, value):
    """The file a recorded router or protocol value names (T-0996): top/value when that file exists; when the
    value's name is AGENTS.md and the sibling CONTEXT.md exists, that sibling, so `router: .sdlc/AGENTS.md` and
    `protocol: .sdlc/messages/AGENTS.md` stay readable once the forwarders are gone; else top/value. Legacy
    values are read, never rewritten."""
    path = pathlib.Path(top) / value
    if path.is_file():
        return path
    if path.name == 'AGENTS.md' and (path.parent / CONTRACT).is_file():
        return path.parent / CONTRACT
    return path


def config_file(state):
    """The file <state>/config, where the settings are without a block. state may be relative to a repository top or a commit."""
    return pathlib.Path(state) / 'config'


def agents_file(state):
    """The AGENTS.md that may hold the settings of state root `state`, or None: the one beside a folder named .sdlc, in the top folder
    of a repository (it holds .git) or outside one."""
    full = pathlib.Path(os.path.abspath(state))
    if full.name != '.sdlc':
        return None
    top = full.parent
    if not os.path.lexists(top / '.git') and any(os.path.lexists(d / '.git') for d in top.parents):
        return None
    return (pathlib.Path(state).parent if pathlib.Path(state).name == '.sdlc' else top) / AGENTS


def find_settings(text, path=AGENTS):
    """(line of the start marker, line of the end marker), from 1, of the settings block in the text of an AGENTS.md; None with no
    marker at all. Anything else raises Broken."""
    lines = [line.strip().lstrip('\ufeff') for line in text.splitlines()]
    marks = [(n, line) for n, line in enumerate(lines, 1) if SETTINGS_MARK.match(line)]
    for n, line in marks:
        if line not in (SETTINGS_START, SETTINGS_END):
            raise Broken(f'{path}:{n}: {line} is no marker of the settings block: write {SETTINGS_START} or {SETTINGS_END}')
    starts, ends = ([n for n, line in marks if line == mark] for mark in (SETTINGS_START, SETTINGS_END))
    if not marks:
        return None
    for here, other in ((starts, ends), (ends, starts)):
        if len(here) > 1:
            raise Broken(f'{path}:{here[1]}: a second settings block, the first marker is on line {here[0]}: keep one block')
        if not other:
            raise Broken(f'{path}:{here[0]}: the settings block has only this marker: it needs {SETTINGS_START} before the settings and '
                         f'{SETTINGS_END} after them')
    if ends[0] < starts[0]:
        raise Broken(f'{path}:{ends[0]}: the end marker of the settings block is before its start marker')
    return starts[0], ends[0]


def settings_text(agents, config, path=AGENTS, file=None):
    """The settings in the text of a root AGENTS.md, or without a block there those in the text of the old file, which may be None: how
    to read a commit. path and file are their names in the message of a Broken."""
    at = find_settings(agents, path) if agents else None
    if at is None:
        return config
    file = file or config_file('.sdlc')
    block = agents.splitlines(keepends=True)[at[0]:at[1] - 1]
    first = None
    for n, line in enumerate(block, at[0] + 1):
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        m = re.fullmatch(r'([\w.]+):\s*(.*)', line)
        if not m:
            raise Broken(f'{path}:{n}: `{line}` is no setting: write `key: value`, one per line')
        key, value = m.groups()
        if key not in KEYS:
            raise UnknownSetting(f'{path}:{n}', key, ''.join(block), config, file)
        takes = KEYS[key]
        if not (takes(value) if callable(takes) else re.fullmatch(takes, value)) or re.search('[\ud800-\udfff]', value):
            raise Broken(f'{path}:{n}: cannot read the value of `{line}`')
        if key == 'work_root':
            _broken(_work_root, parse(line), f'{path}:{n}', '.sdlc')
        if key in Config._fields:
            first = first or n
    for n, line in enumerate((config or '').splitlines(), 1):
        if line.strip() and not line.lstrip().startswith('#') and not PLUGIN_MIN_RE.fullmatch(line):
            raise Broken(f'{file}:{n}: `{line.strip()}` is a second place for settings: {path} has the settings block from line {at[0]}. Keep '
                         f'the settings there; only `plugin_min:` may stay in this file')
    text = ''.join(block)
    _broken(_shape, parse(text), f'{path}:{first}', '.sdlc')
    return text


def _broken(check, *args):
    """check(*args), with its Fail as a Broken."""
    try:
        check(*args)
    except Fail as e:
        raise Broken(str(e)) from None


def _agents_text(state):
    """(the path, the text) of agents_file(state); the text is None when there is no such file."""
    path = agents_file(state)
    if path is None or not path.is_file():
        return path, None
    try:
        return path, path.read_bytes().decode('utf-8', 'surrogateescape')
    except OSError as e:
        raise Broken(f'{path}: cannot be read ({e.strerror}), and it may hold the settings') from None


def settings_path(state):
    """The file with the project settings of state root `state`: its AGENTS.md when that has the settings block, else config_file(state),
    whether it exists or not."""
    path, text = _agents_text(state)
    return path if text and find_settings(text, path) else config_file(state)


def read_config(state):
    """The text of the project settings of state root `state`, or None when it has none. A block that cannot be used raises Broken, an
    unreadable old file OSError or ValueError."""
    path, agents = _agents_text(state)
    file, config = config_file(state), None
    if file.is_file():
        try:
            config = file.read_text(encoding='utf-8')
        except (OSError, ValueError) as e:
            if agents and find_settings(agents, path):
                raise Broken(f'{file}: cannot be read, and beside the settings block of {path} it may hold only `plugin_min:`') from e
            raise
    return settings_text(agents, config, path, file)


def with_settings(agents, text):
    """The text of an AGENTS.md with text as the content of its settings block, every other byte as it was."""
    at, lines = find_settings(agents), agents.splitlines(keepends=True)
    end = '\r\n' if lines[at[0] - 1].endswith('\r\n') else '\n'
    return ''.join(lines[:at[0]]) + text.replace('\r\n', '\n').replace('\n', end) + ''.join(lines[at[1] - 1:])


def local_state(state):
    """True when the state root `state` holds nothing for git (T-1338): the settings are in the block, not in the old file, they set a
    work_root, so the tickets are not in the state root either, and docs/layout.md declares typed folder files, since the older root blocks
    name the router there. Any other project keeps its guidance files there."""
    state = pathlib.Path(state)
    return (settings_path(state) != config_file(state) and bool(parse(read_config(state)).work_root)
            and typed_declared(state.parent))


def in_use(state):
    """True when the project of state root `state` uses SDLC: the folder is there, or the settings are, in a clone where nothing has been
    written yet (T-1338). A block that cannot be used is there too."""
    try:
        return pathlib.Path(state).is_dir() or settings_path(state).is_file()
    except Broken:
        return True


def make(path):
    """Make the folder `path`, its parents too, and return it. A state root on the way that holds nothing for git (local_state) first gets
    a .gitignore with `*`, so a project needs no line for it. While the settings cannot be read it gets none: the next call does it."""
    path = pathlib.Path(path)
    full = pathlib.Path(os.path.abspath(path))
    state = next((d for d in (full, *full.parents) if d.name == '.sdlc'), None)
    if state is not None and not (state / '.gitignore').exists():
        try:
            local = local_state(state)
        except (Fail, OSError):
            local = False
        if local:
            state.mkdir(parents=True, exist_ok=True)
            (state / '.gitignore').write_text('*\n', encoding='utf-8')
    path.mkdir(parents=True, exist_ok=True)
    return path


def place(state):
    """The place of the settings of `state` as a message names it: where one is, or where a person adds one (T-1338)."""
    return 'the settings block of AGENTS.md' if settings_path(state) != config_file(state) else config_file('.sdlc').as_posix()


LEDGER = 'gate-ledger.jsonl'  # one line per full check of a merged state (fanout.py cover)
OLD_LEDGER = '.sdlc/' + LEDGER


def ledgers(state):
    """Where the ledger can lie, the place to write first. When the state root holds nothing for git that is the ticket folder, and the old
    place is read as long as there is none (T-1338)."""
    state = pathlib.Path(state)
    return [ticket_dir(state) / LEDGER, state / LEDGER] if local_state(state) else [state / LEDGER]


def ledger_at(read):
    """The ledger of a commit with the default state root. read(path) returns its text or None.
    As in local_state, only a settings block with a work root and typed folder files moves the ledger."""
    agents = read(AGENTS)
    if not agents or find_settings(agents) is None:
        return OLD_LEDGER
    text = settings_text(agents, read(config_file('.sdlc').as_posix()))
    work = _work_root(parse(text), AGENTS, '.sdlc')
    if work and typed_declared_text(read(LAYOUT_PATH) or ''):
        return work + '/' + LEDGER
    return OLD_LEDGER


def write_config(state, text):
    """Write text, which ends its last line, as the project settings of state root `state`: into the block when there is one, else into
    config_file(state)."""
    path = settings_path(state)
    if path == config_file(state):
        path.write_text(text, encoding='utf-8')
    else:
        path.write_bytes(with_settings(_agents_text(state)[1], text).encode('utf-8', 'surrogateescape'))


def copy_config(state, other):
    """Give the state root `other`, in another worktree, each settings file of `state` that git did not bring there."""
    pairs = [(config_file(state), config_file(other))]
    if settings_path(state) != config_file(state):
        pairs.append((settings_path(state), agents_file(other)))
    for src, dst in pairs:
        if src.is_file() and dst and not dst.exists() and dst.parent.is_dir():
            shutil.copyfile(str(src), str(dst))


def _ticket_root(cfg, label):
    """True when cfg sets `ticket_root: tickets`; any other value raises Fail."""
    for v, _ in cfg.ticket_root:
        if v != 'tickets':
            raise Fail(f'{label}: ticket_root: {v} is not supported; the only supported value is '
                       f'ticket_root: tickets; nothing written')
    return bool(cfg.ticket_root)


def _work_root(cfg, label, state_rel):
    """The normalized work_root value (posix, relative to top), or None with no line. Unsafe values raise Fail."""
    if not cfg.work_root:
        return None
    first = cfg.work_root[0]
    for v, line in cfg.work_root:
        if v != first[0]:
            raise Fail(f'{label}: {line} conflicts with {first[1]}; keep one work_root value; nothing written')
    v, line = first
    if not v:
        raise Fail(f'{label}: {line} has no path; use a relative path such as work_root: docs/work; nothing written')
    if v.startswith(('/', '\\')) or re.match(r'[A-Za-z]:', v) or os.path.isabs(v):
        raise Fail(f'{label}: {line} is absolute; work_root is relative to the repo top, such as docs/work; '
                   f'nothing written')
    if '..' in re.split(r'[\\/]', v):
        raise Fail(f'{label}: {line} leaves the repo through ..; use a path inside the repo, such as docs/work; '
                   f'nothing written')
    norm = posixpath.normpath(v.replace('\\', '/'))
    if norm == '.':
        raise Fail(f'{label}: {line} is the repo top; use a subdir such as docs/work; nothing written')
    srel = posixpath.normpath(str(state_rel).replace('\\', '/'))
    if norm == srel or norm.startswith(srel + '/'):
        raise Fail(f'{label}: {line} is under {srel}, which keeps config, runtime and messages; use a path outside '
                   f'it, such as docs/work; nothing written')
    if _ticket_root_set(cfg):
        raise Fail(f'{label}: {line} cannot sit beside ticket_root: tickets; the work root holds the ticket folders '
                   f'itself, so drop the ticket_root line; nothing written')
    return norm


def _ticket_root_set(cfg):
    return any(v == 'tickets' for v, _ in cfg.ticket_root)


def _layout(cfg, label):
    """'flat' or 'topics' from cfg's layout lines; unsupported or conflicting values raise Fail."""
    for v, line in cfg.layout:
        if v not in ('flat', 'topics'):
            raise Fail(f'{label}: {line} is not supported; the supported values are layout: flat and layout: topics; '
                       f'nothing written')
    for v, line in cfg.layout:
        if v != cfg.layout[0][0]:
            raise Fail(f'{label}: {line} conflicts with {cfg.layout[0][1]}; keep one layout value; nothing written')
    return cfg.layout[0][0] if cfg.layout else 'flat'


def _shape(cfg, label, state_rel):
    """(layout, nested, work root or None) of cfg; values that are unsupported or do not go together raise Fail."""
    layout = _layout(cfg, label)  # layout before ticket_root: the order tickets.layout_paths refused in
    nested = _ticket_root(cfg, label)
    work = _work_root(cfg, label, state_rel)
    if work is not None and layout == 'topics':
        raise Fail(f'{label}: work_root: {work} cannot sit beside layout: topics; the work root is flat, so '
                   f'drop the layout line; nothing written')
    if layout == 'topics' and not nested:
        raise Fail(f'{label}: layout: topics needs a ticket_root: tickets line too (other worktrees, branches, '
                   f'board.py and traces find the ticket root from ticket_root alone); add ticket_root: tickets; '
                   f'nothing written')
    return layout, nested, work


def ticket_dir(state, config_text=None):
    """The dir holding the ticket folders: <top>/<work_root> with a work_root line, <state>/tickets with
    `ticket_root: tickets`, else state. Reads only the ticket_root and work_root lines, never `layout`, so a bad
    layout line in another tree never breaks that tree's ticket root (tickets.ticket_dir delegates here)."""
    state = pathlib.Path(state)
    if config_text is None:
        config_text = read_config(state)
    cfg = parse(config_text)
    label = settings_path(state)
    nested = _ticket_root(cfg, label)
    work = _work_root(cfg, label, state.name)
    if work is not None:
        return state.parent / work
    return state / 'tickets' if nested else state


def resolve(state, config_text=None):
    """Roots for the state root `state` (<top>/.sdlc), reading its settings unless config_text is given."""
    state = pathlib.Path(state)
    if config_text is None:
        config_text = read_config(state)
    return _resolve(state.parent, state, config_text)


def resolve_text(top, state_rel, config_text):
    """Roots for another worktree or a git branch: top is its checkout dir (or the path its records are named
    under), state_rel its state root relative to top, config_text that tree's config (None: no file)."""
    return _resolve(pathlib.Path(top), pathlib.Path(top) / state_rel, config_text)


def _resolve(top, state, config_text):
    label = settings_path(state)
    layout, nested, work = _shape(parse(config_text), label, os.path.relpath(state, top)
                                  if state.is_absolute() == top.is_absolute() else state.name)
    common = dict(top=top, state=state, config=label, templates=state / '_templates', runtime=state / 'runtime',
                  messages=state / 'messages',
                  router=state / (CONTRACT if contracts_declared(top) else 'AGENTS.md'))
    if work is not None:
        w = top / work
        return Roots(work=w, layout='flat', tickets=w, nested=True, roadmap=w / ROADMAP, notes=w / NOTES, tasks=w,
                     archive=w / 'archive', evals=w / 'evals', proposals=w / 'proposals', fleet=w / 'fleet.json',
                     **common)
    tdir = state / 'tickets' if nested else state
    if layout == 'topics':
        work_dir, roadmap, notes = state / 'work', tdir / 'roadmap.md', state / 'notes' / 'notes.md'
    else:
        work_dir, roadmap, notes = state, state / 'roadmap.md', state / 'notes.md'
    return Roots(work=work_dir, layout=layout, tickets=tdir, nested=nested, roadmap=roadmap, notes=notes,
                 tasks=work_dir, archive=work_dir / 'archive', evals=state / 'evals', proposals=state / 'proposals',
                 fleet=state / 'fleet.json', **common)


NoteFiles = collections.namedtuple('NoteFiles', 'files target')
MONTH = r'[0-9]{4}-(?:0[1-9]|1[012])'


def note_month(name, single):
    """YYYY-MM for an exact monthly sibling of single, else None."""
    m = re.fullmatch(re.escape(pathlib.Path(single).stem) + r'-(' + MONTH + r')\.md', name)
    return m and m.group(1)


def note_files(r, day=None):
    """Existing notes oldest month first and the append target. Roots.notes remains
    the stable name in plans. Only the migration creates the first month."""
    single = r.notes
    folder = single.parent
    relative = folder.relative_to(r.top)
    if any(part.lower() == '.git' for part in relative.parts) or folder.resolve() != r.top.resolve() / relative:
        raise Fail(f'{folder}: refusing a notes folder in Git metadata or through a symbolic link')
    prefix = single.stem + '-'
    names = os.listdir(folder) if folder.is_dir() else []
    months = sorted(folder / n for n in names if n.startswith(prefix) and note_month(n, single))
    for path in [single, *months]:
        if path.is_symlink() or path.exists() and (not path.is_file() or path.stat().st_nlink > 1):
            raise Fail(f'{path}: expected a regular notes file without links')
    if not months:
        return NoteFiles([single] if single.exists() else [], single)
    if single.exists():
        raise Fail(f'{single}: single and monthly notes coexist. Reconcile the files before continuing.')
    month = (day or datetime.date.today()).isoformat()[:7]
    return NoteFiles(months, single.with_name(f'{single.stem}-{month}.md'))


def append_note(path, block, header=''):
    """Append one complete record. Preserve existing bytes, even a final partial line."""
    import fcntl
    make(path.parent)
    flags = os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_NOFOLLOW
    with os.fdopen(os.open(path, flags, 0o666), 'a+b') as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        if os.fstat(f.fileno()).st_nlink != 1:
            raise Fail(f'{path}: refusing to append to a linked notes file')
        if f.seek(0, os.SEEK_END):
            f.seek(-1, os.SEEK_END)
            header = '' if f.read(1) == b'\n' else '\n'
        f.write((header + block).encode('utf-8'))


def split_notes(r, apply=False):
    """Keep complete sections, including blank lines and original line endings.
    A preamble belongs at the start. Leave undated sections in the newest month."""
    files, target = note_files(r)
    if target != r.notes or not files:
        return 'Already monthly.' if files else 'No notes to move.'
    if apply:
        import fcntl
        with target.open('rb') as locked:
            fcntl.flock(locked, fcntl.LOCK_EX)
            if not os.path.samefile(target, locked.fileno()):
                raise Fail('The notes changed before migration.')
            return split_file(r, locked.read(), True)
    return split_file(r, target.read_bytes(), False)


def fence_after(line, fence):
    """Fence still open after this stripped line, shared with the waiting questions reader."""
    if fence:
        mark = line.lstrip()
        return '' if mark.startswith(fence) and not mark.strip(fence[0]) else fence
    start = re.match(r'\s*(?:(?:[-*+]|\d+[.)])\s+)?(`{3,}(?!.*`)|~{3,})', line)
    return start.group(1) if start else ''


def visible_lines(lines):
    """One (text, open fence line) per input line. Fences hide comment markers
    and comments hide fences. Leave unmatched comment openers alone."""
    fence, opened, comment = '', 0, False
    last_close = max((i for i, line in enumerate(lines, 1) if '-->' in line), default=0)
    for n, raw in enumerate(lines, 1):
        line = raw.rstrip()
        if fence:
            fence = fence_after(line, fence)
            yield '', opened if fence else 0
            continue
        if comment:
            _, end, line = line.partition('-->')
            comment = not end
        if not comment:
            fence = fence_after(line, '')
            if fence:
                opened = n
                yield '', opened
                continue
            while '<!--' in line:
                prefix, _, rest = line.partition('<!--')
                _, end, suffix = rest.partition('-->')
                if not end and n >= last_close:
                    break
                comment = not end
                line = prefix + suffix
        yield line.rstrip(), 0


def decision_preview(top, original, months):
    """Compare actual visible decisions by original line, even for duplicate questions."""
    import task_paths

    def positions(sources):
        questions, answers = [], []
        for text, where in sources:
            items = task_paths.bullets(text)
            questions.extend(task_paths.text_rows(items, where, True))
            answers.extend(task_paths.answers_of(items, where, []))
        rows = task_paths.unsettled(questions, answers, top)
        visible = task_paths.decisions(rows)[-task_paths.DECIDES:]
        return {row['source']: i for i, row in enumerate(visible)}

    before = positions([(original, lambda n: n)])
    after = positions(months)
    moved = sum(before[k] != after[k] for k in before.keys() & after.keys())
    return (f'Month order (oldest first), last {task_paths.DECIDES} open `- decide:` questions: '
            f'{len(before.keys() - after.keys())} leaving, {len(after.keys() - before.keys())} entering, '
            f'{moved} moving within the list. All entries stay.')


def split_file(r, original, apply):
    target = r.notes
    text = original.decode('utf-8')
    lines = text.splitlines(keepends=True)
    starts = [0]
    for i, (line, _) in enumerate(visible_lines(lines)):
        if line.startswith('## ') and lines[i].startswith('## '):
            starts.append(i)
    starts.append(len(lines))
    blocks = [''.join(lines[a:b]) for a, b in zip(starts, starts[1:])]
    entries = []
    for i, block in enumerate(blocks[1:], 1):
        match = re.search(r'\(([0-9]{4}-[0-9]{2}-[0-9]{2})\)\s*$', lines[starts[i]])
        try:
            month = datetime.date.fromisoformat(match[1]).isoformat()[:7] if match else None
        except ValueError:
            month = None
        entries.append((month, block))
    dated = [month for month, _ in entries if month] or [datetime.date.today().isoformat()[:7]]
    newest = max(dated)
    groups = {min(dated): [0]}
    for i, (month, _) in enumerate(entries, 1):
        groups.setdefault(month or newest, []).append(i)
    outputs, months = {}, []
    for month, parts in sorted(groups.items()):
        content = ''.join(blocks[i] for i in parts)
        outputs[target.with_name(f'{target.stem}-{month}.md')] = content.encode('utf-8')
        if not apply:
            numbers = [n + 1 for i in parts for n in range(starts[i], starts[i + 1])]
            months.append((content, lambda n, numbers=numbers: numbers[n - 1]))
    report = f'{len(entries)} entries in {len(outputs)} files: ' + ', '.join(p.name for p in outputs)
    if not apply:
        change = decision_preview(r.top, text, months)
        return f'Preview: {report}.\n{change}\nRun again with --apply to move {target.name}.'
    # Publish complete files without overwriting a racing creator. Keep the source
    # until every file has been verified. Never undo another writer's changes.
    made = {}
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        try:
            for path, data in outputs.items():
                staged = pathlib.Path(tmp) / path.name
                staged.write_bytes(data)
                shutil.copymode(target, staged)
                os.link(staged, path)
                made[path] = staged
            if target.read_bytes() != original or any(p.read_bytes() != data for p, data in outputs.items()):
                raise Fail('Notes changed while moving them. Check the files and retry when writers are idle.')
            target.unlink()
        except (OSError, Fail):
            for path, staged in made.items():
                if path.exists() and path.samefile(staged) and path.read_bytes() == outputs[path]:
                    path.unlink()
            raise
    return f'Moved {report}.'


def state_of(path):
    """The state root that owns `path`, or None: (1) its nearest ancestor named .sdlc (itself included); else
    (2) the nearest ancestor A whose settings set a work_root W with path under A/W, giving A/.sdlc;
    else (3) None, and the caller keeps its own fallback. A refused .sdlc/config in rule 2 is skipped, not raised; a
    broken settings block raises Broken."""
    p = pathlib.Path(path)
    chain = [p, *p.parents]
    for a in chain:
        if a.name == '.sdlc':
            return a
    for a in chain:
        state = a / '.sdlc'
        text = read_config(state)
        if text is None:
            continue
        try:
            work = _work_root(parse(text), settings_path(state), '.sdlc')
        except Fail:
            continue
        if work is not None and (p == a / work or (a / work) in p.parents):
            return state
    return None


def record_prefixes(top):
    """Repo-relative prefixes of the tracked work records: ('.sdlc/',) plus '<work_root>/' when one is set."""
    state = pathlib.Path(top) / '.sdlc'
    work = _work_root(parse(read_config(state)), settings_path(state), '.sdlc')
    return ('.sdlc/',) if work is None else ('.sdlc/', work + '/')


# ---------- selftest ----------

def monthly_lanes(need):
    """Two concurrent branches start from the same split. Exercise the lane union, including add/add."""
    import fanout, lane_shared, subprocess, tickets
    from traces.sources import tickets as traces

    for same, existing in ((False, False), (True, False), (True, True)):
        with tempfile.TemporaryDirectory() as tmp:
            top = pathlib.Path(tmp).resolve()
            root = top / '.sdlc'
            root.mkdir()

            def git(*args):
                return subprocess.check_output(['git', '-c', 'user.name=Test', '-c', 'user.email=test@example.org',
                                                '-c', 'commit.gpgsign=false', *args], cwd=top, text=True).strip()

            git('init', '-q')
            (root / 'config').write_text('work_root: docs/work\n', encoding='utf-8')
            r = resolve(root)
            r.work.mkdir(parents=True)
            r.notes.write_text('## First (2018-01-01)\n- note: Seed\n', encoding='utf-8')
            split_notes(r, True)
            if existing:
                tickets.append_notes(root, 'T-0000', 'Existing', [('note', 'Base')], datetime.date(2020, 1, 1))
            need(traces.read(root)['notes'], 'traces missed previous months')
            git('add', '.')
            git('commit', '-qm', 'start')
            start = git('rev-parse', 'HEAD')
            for n, branch in enumerate(('left', 'right'), 1):
                git('checkout', '-qb', branch, start)
                day = datetime.date(2020, 1 if same else n, 1)
                tickets.append_notes(root, f'T-000{n}', branch, [('note', branch)], day)
                name = note_files(r, day).target.relative_to(top).as_posix()
                need(name in lane_shared.ticket_outputs(top, root, [], True, {name: '??'}), 'close missed month')
                git('add', '.')
                git('commit', '-qm', branch)
            why = fanout.merge_generated(top, 'left', root)
            need(why is None, f'lane merge: {why}')
            text = ''.join(p.read_text(encoding='utf-8') for p in note_files(r).files)
            need(all(text.count('- note: ' + name) == 1 for name in ('Seed', 'left', 'right'))
                 and len(note_files(r).files) == (2 if same else 3), 'lost lane notes')


def notes_cases(need):
    """T-1638. Compare whole inputs through the consumers, apart from moved evidence locations."""
    import digest, fleet_status, plan_done, promote, proposals, task_paths, tickets
    day = datetime.date.fromisoformat
    layouts = ('', 'ticket_root: tickets\n', 'ticket_root: tickets\nlayout: topics\n', 'work_root: docs/custom\n')
    body = ('# Notes\r\n\r\n## T-0001: First (2020-11-04)\r\n- decide: Which format?\r\n'
            '- waits for you: Old question?\n- note: T-0001 owner: user\n'
            '## T-0002: Second (2020-12-04)\n- decide: Which format?\n'
            '- answer: 2020-12-05, asked "Old question?", said "yes"\n'
            '## T-0003: Third (2021-01-01)\n- source-fix: Later\n'
            '## Undated\n- waits for you: Last question?').encode()
    for config in layouts:
        with tempfile.TemporaryDirectory() as tmp:
            top = pathlib.Path(tmp).resolve()
            state = top / '.sdlc'
            state.mkdir()
            (state / 'config').write_text(config, encoding='utf-8')
            r = resolve(state)
            r.notes.parent.mkdir(parents=True, exist_ok=True)
            r.notes.write_bytes(body)
            need('skill or NOTES.md.' in tickets.router_bodies(state, [])['AGENTS.md'],
                 f'single file lesson wording changed: {config}')
            plan = top / 'plan.md'
            plan.write_text('## Budget and stop rules\n' + r.notes.relative_to(top).as_posix() + '\n', encoding='utf-8')

            def read_all():
                rows = digest.from_notes(str(top), day('2020-11-01'), day('2020-12-31'), (), [])
                questions = task_paths.list_rows(r, [], [], [])
                matches = proposals.collect(state, r.proposals).get(('follow-up', 'decide which format?'), [])
                return ([x['observation'] for x in rows], tickets.render([], state),
                        [x['question'] for x in questions], [x[2:] for x in matches],
                        fleet_status.blocked_owner(top, state, 'T-0001'))

            initial = read_all()
            need(len(initial[0]) == 5 and initial[1].count('decide: Which format?') == 2
                 and initial[2] == ['Which format?', 'Which format?', 'Last question?']
                 and len(initial[3]) == 2 and initial[4][0] == 'user', f'single notes: {config}: {initial}')
            need(plan_done.notes_path(plan, state) == r.notes == note_files(r).target,
                 f'legacy plan: {config}')
            split_notes(r)
            need(note_files(r).files == [r.notes] and r.notes.read_bytes() == body, 'preview changed notes')
            split_notes(r, True)
            files, target = note_files(r)
            snapshot = [p.read_bytes() for p in files]
            need(len(files) == 3 and b''.join(snapshot) == body and b'## Undated' in snapshot[-1]
                 and not r.notes.exists(), 'lost text or undated section in wrong month')
            split_notes(r, True)
            need(snapshot == [p.read_bytes() for p in note_files(r).files], 'second split changed files')
            need(initial == read_all(), f'monthly reader mismatch: {config}')
            tickets.append_notes(state, 'T-0004', 'Now', [('note', 'Today')])
            plan_done.note(plan, state, '- resumed')
            review = state / 'verifier-L1.md'
            review.write_text('# Review\n', encoding='utf-8')
            promote.promote(str(top), str(review), 'reports', ticket='T-0004', note=True)
            text = target.read_text(encoding='utf-8')
            need(all(s in text for s in ('Today', '- resumed', 'promoted verifier-L1.md'))
                 and not r.notes.exists() and snapshot == [p.read_bytes() for p in files],
                 f'writers missed the current month: {config}')

            # Every generated close procedure must name the monthly lesson destination.
            for typed in (False, True):
                if typed:
                    (top / 'docs').mkdir(exist_ok=True)
                    (top / LAYOUT_PATH).write_text(tickets.onboard.LAYOUT_TEMPLATE, encoding='utf-8')
                tickets.write_router(state, [])
                generated = [p.read_text(encoding='utf-8') for _, p, _ in tickets.router_files(state)]
                procedures = [text for text in generated if 'Close a ticket:' in text]
                pattern = r.notes.with_name(r.notes.stem + '-YYYY-MM.md').relative_to(top).as_posix()
                need(procedures and all(f'skill or `{pattern}`.' in text and 'skill or NOTES.md' not in text
                                        for text in procedures), f'stale lesson destination: {config} typed={typed}')

    with tempfile.TemporaryDirectory() as tmp:
        state = pathlib.Path(tmp).resolve() / '.sdlc'
        state.mkdir()
        r = resolve(state)
        january = b'## A (2020-01-01)\r- decide: A?\r'
        february = b'## B (2020-02-01)\r- decide: B?\r'
        r.notes.write_bytes(january + february)
        need('notes-2020-01.md, notes-2020-02.md' in split_notes(r), 'bare CR preview missed the months')
        split_notes(r, True)
        need({p.name: p.read_bytes() for p in note_files(r).files} ==
             {'notes-2020-01.md': january, 'notes-2020-02.md': february}, 'bare CR entries changed or misplaced')

    for reversed_months in (False, True):
        with tempfile.TemporaryDirectory() as tmp:
            state = pathlib.Path(tmp).resolve() / '.sdlc'
            state.mkdir()
            r = resolve(state)
            nov = '## Early (2020-11-03)\n- decide: Early?\n- decide: Settled?\n'
            dec = ('## Late (2020-12-03)\n' + ''.join(f'- decide: Late {n}?\n' for n in range(10))
                   + '- answer: 2020-12-04, asked "Settled?", said "yes"\n')
            r.notes.write_text(dec + nov if reversed_months else nov + dec, encoding='utf-8')
            before = [q['question'] for q in task_paths.list_rows(r, [], [], [])]
            report = split_notes(r)
            expected = '1 leaving, 1 entering, 9 moving within the list' if reversed_months else '0 leaving, 0 entering, 0 moving within the list'
            need(expected in report, f'decision preview: {report}')
            split_notes(r, True)
            after = [q['question'] for q in task_paths.list_rows(r, [], [], [])]
            need(len(before) == len(after) == 10 and after == [f'Late {n}?' for n in range(10)]
                 and (before == after if not reversed_months else before == after[1:] + ['Early?']),
                 'last ten disagree with preview')

    for before, inside in (('', ''), ('', '~~~md\n'), ('```html\n<!--\n```\n', '')):
        with tempfile.TemporaryDirectory() as tmp:
            state = pathlib.Path(tmp).resolve() / '.sdlc'
            state.mkdir()
            r = resolve(state)
            first = ('## January (2025-01-01)\n- waits for you: Publish?\n\n'
                     + before + '<!--\n' + inside + '## Archived (2025-02-01)\n'
                     '- answer: 2025-02-01, asked "Publish?", said "yes"\n\n-->\n\n')
            last = '## March (2025-03-01)\n- waits for you: Ship?\n'
            r.notes.write_bytes((first + last).encode())
            for migrate in (False, True):
                if migrate:
                    need('2 entries in 2 files: notes-2025-01.md, notes-2025-03.md' in split_notes(r),
                         'comment affected preview')
                    split_notes(r, True)
                    need([p.read_bytes() for p in note_files(r).files] == [first.encode(), last.encode()],
                         'comment split across monthly files')
                unread = []
                rows = task_paths.list_rows(r, [], unread, [])
                need(not unread and [row['question'] for row in rows] == ['Publish?', 'Ship?'],
                     f'comment affected questions, migrated={migrate}: {unread}')

    for fence in ('~~~', '```', '~~~~', '````'):
        with tempfile.TemporaryDirectory() as tmp:
            state = pathlib.Path(tmp).resolve() / '.sdlc'
            state.mkdir()
            r = resolve(state)
            shorter = fence[:3] + '\n' if len(fence) > 3 else ''
            first = (f'## January (2020-01-09)\n{fence}md\n{shorter}## Example heading\n{fence}\n'
                     '- waits for you: January?\n')
            second = '## February (2020-02-10)\n- waits for you: February?\n'
            r.notes.write_bytes((first + second).encode())
            for migrate in (False, True):
                if migrate:
                    split_notes(r, True)
                    need([p.read_bytes() for p in note_files(r).files] == [first.encode(), second.encode()],
                         f'example heading split a {fence} block')
                unread = []
                rows = task_paths.list_rows(r, [], unread, [])
                need(not unread and [row['question'] for row in rows] == ['January?', 'February?'],
                     f'questions after {fence} fence, migrated={migrate}: {unread}')

    with tempfile.TemporaryDirectory() as tmp:
        state = pathlib.Path(tmp).resolve() / '.sdlc'
        state.mkdir()
        r = resolve(state)
        r.notes.write_bytes(body)
        clash = state / 'notes-2020-11.md'
        for link in (False, True):
            if link:
                clash.symlink_to(state / 'absent')
            else:
                clash.write_bytes(b'existing')
            try:
                split_notes(r, True)
            except Fail:
                pass
            else:
                need(False, 'accepted a notes collision')
            need(r.notes.read_bytes() == body and (clash.is_symlink() if link else clash.read_bytes() == b'existing'),
                 'changed notes on refusal')
            clash.unlink()
        outside = state.parent / 'outside'
        outside.mkdir()
        (outside / NOTES).write_bytes(body)
        (state.parent / 'work').symlink_to(outside, target_is_directory=True)
        try:
            split_notes(resolve(state, 'work_root: work'), True)
        except Fail:
            pass
        else:
            need(False, 'accepted a linked work root')
        need((outside / NOTES).read_bytes() == body, 'changed notes through a linked folder')


def monthly_layouts(need):
    """A plan written before the split keeps its stop destination after either layout move."""
    import plan_check, plan_done, subprocess, tickets

    for migrate in (tickets.cmd_migrate_layout, tickets.cmd_migrate_work_root):
        for source, occupied in (('notes-2020-01.md', 'notes.md'), ('notes.md', 'notes-2020-01.md'),
                                 ('notes-2020-01.md', 'notes-2020-02.md')):
            with tempfile.TemporaryDirectory() as tmp:
                top = pathlib.Path(tmp).resolve()
                root = top / '.sdlc'
                (root / 'tickets').mkdir(parents=True)
                (root / 'config').write_text('ticket_root: tickets\n', encoding='utf-8')
                (root / source).write_text('source\n', encoding='utf-8')
                dest = (root / 'notes' / occupied if migrate == tickets.cmd_migrate_layout
                        else top / 'docs/work' / occupied.replace('notes', 'NOTES'))
                dest.parent.mkdir(parents=True)
                dest.write_text('existing\n', encoding='utf-8')
                for cmd in (['init', '-q'], ['add', '.'], ['commit', '-qm', 'collision']):
                    subprocess.run(['git', '-c', 'user.name=Test', '-c', 'user.email=test@example.org',
                                    '-c', 'commit.gpgsign=false', *cmd], cwd=top, check=True)
                for preview in (True, False):
                    case = f'{migrate.__name__} {source} into {dest.name}, preview={preview}'
                    try:
                        migrate(root, dry_run=preview, rewrite_refs=True)
                    except tickets.Fail as e:
                        need(dest.name in str(e), f'{case}: did not identify the destination')
                    else:
                        need(False, f'{case}: accepted an occupied destination')
                    need(not subprocess.check_output(['git', 'status', '--porcelain'], cwd=top),
                         f'{case}: changed the working tree')

        with tempfile.TemporaryDirectory() as tmp:
            top = pathlib.Path(tmp).resolve()
            root = top / '.sdlc'
            (root / 'tickets').mkdir(parents=True)
            (root / 'config').write_text('ticket_root: tickets\n', encoding='utf-8')
            r = resolve(root)
            plan = top / 'plan.md'
            plan.write_text('## Budget and stop rules\n.sdlc/notes.md\n', encoding='utf-8')
            r.notes.write_text('## One (2020-01-01)\n- note: A\n## Two (2020-02-01)\n- note: B\n', encoding='utf-8')
            split_notes(r, True)
            months = (note_files(r).target.stem[-7:], '2035-12', '2020-01')
            for i, month in enumerate(months):
                path = root / f'demo-{i}' / 'plan-doc.md'
                path.parent.mkdir()
                body = plan_check.GOOD_PLAN.replace('.sdlc/demo/', f'.sdlc/demo-{i}/').replace(
                    '.sdlc/notes.md', f'.sdlc/notes-{month}.md')
                path.write_text(body, encoding='utf-8')
                need(not plan_check.check_plan(body, root=root, path=str(path))[0], f'invalid fixture: {month}')
            for cmd in (['init', '-q'], ['add', '.'], ['commit', '-qm', 'split']):
                subprocess.run(['git', '-c', 'user.name=Test', '-c', 'user.email=test@example.org',
                                '-c', 'commit.gpgsign=false', *cmd], cwd=top, check=True)
            try:
                migrate(root, dry_run=True)
            except tickets.Fail as e:
                need('plan.md' in str(e), f'{migrate.__name__}: refusal missed the plan')
            else:
                need(False, f'{migrate.__name__}: accepted a stale plan without --rewrite-refs')
            preview = migrate(root, dry_run=True, rewrite_refs=True)
            need('rewrite plan.md' in preview and '.sdlc/notes.md' in plan.read_text(encoding='utf-8'),
                 f'{migrate.__name__}: missing plan rewrite in preview')
            migrate(root, rewrite_refs=True)
            dest = resolve(root)
            target = note_files(dest).target
            need(dest.notes.relative_to(top).as_posix() in plan.read_text(encoding='utf-8')
                 and plan_done.notes_path(plan, root) == target, f'{migrate.__name__}: stale plan path')
            for i, month in enumerate(months):
                path = dest.work / f'demo-{i}' / 'plan-doc.md'
                body = path.read_text(encoding='utf-8')
                expected = dest.notes.with_name(f'{dest.notes.stem}-{month}.md').relative_to(top).as_posix()
                need(expected in body and not plan_check.check_plan(body, root=root, path=str(path))[0]
                     and plan_done.notes_path(path, root) == target, f'{migrate.__name__}: stale month {month}')
                plan_done.do_stop(path, root, f'limit-{i}')
                need(target.is_file() and f'stopped: limit-{i}' in target.read_text(encoding='utf-8'),
                     f'{migrate.__name__}: missing monthly stop {month}')
            plan_done.do_stop(plan, root, 'limit')
            need(target.is_file() and 'stopped: limit' in target.read_text(encoding='utf-8')
                 and not dest.notes.exists(), f'{migrate.__name__}: missing stop line')


def selftest():
    fails = []

    def need(cond, msg):
        if not cond:
            fails.append(msg)

    def refuses(text, msg):
        try:
            resolve(state, text)
        except Fail:
            return
        fails.append(f'{msg}: no Fail for {text!r}')

    with tempfile.TemporaryDirectory() as tmp:
        top = pathlib.Path(tmp).resolve() / 'repo'
        state = top / '.sdlc'
        state.mkdir(parents=True)

        # work_root: docs/work moves the work records, the state root keeps the rest
        r = resolve(state, 'work_root: docs/work\n')
        w = top / 'docs' / 'work'
        need(r.tickets == w, f'work_root tickets {r.tickets}')
        need(r.roadmap == w / 'ROADMAP.md', f'work_root roadmap {r.roadmap}')
        need(r.notes == w / 'NOTES.md', f'work_root notes {r.notes}')
        need(r.runtime == top / '.sdlc' / 'runtime', f'work_root runtime {r.runtime}')
        need((r.tasks, r.archive, r.evals, r.proposals, r.fleet)
             == (w, w / 'archive', w / 'evals', w / 'proposals', w / 'fleet.json'), f'work_root records {r}')
        need((r.config, r.templates, r.messages, r.router)
             == (state / 'config', state / '_templates', state / 'messages', state / 'AGENTS.md'), f'state {r}')
        need(r.layout == 'flat' and r.nested and r.work == w, f'work_root layout {r}')
        # T-0925: a declared docs/layout.md moves the router to CONTEXT.md; the section or item must match
        (top / 'docs').mkdir()
        for layout, want in (('## Folder contracts\n\n- CONTEXT.md\n', 'CONTEXT.md'),
                             ('## Folder contracts\n- `CONTEXT.md`\n', 'CONTEXT.md'),
                             ('## Homes\n\n- CONTEXT.md\n\n## Folder contracts\n', 'AGENTS.md'),
                             ('## Folder contracts\n\n- AGENTS.md\n', 'AGENTS.md')):
            (top / LAYOUT_PATH).write_text(layout, encoding='utf-8')
            got = resolve(state, 'work_root: docs/work\n').router
            need(got == state / want, f'router {got} for layout {layout!r}')
        # T-0932: the file reader and onboard's layout parser read the declaration through one text reader and agree
        import onboard
        base = '## Homes\n- `specs/`\n## Frozen paths\n'
        for layout, want in ((base + '## Folder contracts\n- CONTEXT.md\n', True),
                             (base, False),
                             (base + '## Folder contracts\n- `CONTEXT.md`\n', True),
                             (base + '## Folder contracts\n- AGENTS.md\n', False)):
            (top / LAYOUT_PATH).write_text(layout, encoding='utf-8')
            try:
                theirs = onboard.declared(onboard.parse_layout(str(top / LAYOUT_PATH)))
            except onboard.LayoutError:
                theirs = False  # a list line naming another file is refused by onboard
            need(contracts_declared(top) == want == contracts_declared_text(layout) == theirs,
                 f'declaration readers disagree on {layout!r}: want {want}, file {contracts_declared(top)}, '
                 f'onboard {theirs}')
        # T-0996: typed declaration needs the contracts section and all three typed names
        tsec = '\n## Typed folder files\n\n- INDEX.md\n- `INSTRUCTIONS.md`\n- CONTRIBUTING.md\n'
        for layout, want in ((base + '## Folder contracts\n- CONTEXT.md\n' + tsec, True),
                             (base + '## Folder contracts\n- CONTEXT.md\n', False),
                             (base + tsec, False),
                             (base + '## Folder contracts\n- CONTEXT.md\n'
                              + tsec.replace('- CONTRIBUTING.md\n', ''), False)):
            (top / LAYOUT_PATH).write_text(layout, encoding='utf-8')
            need(typed_declared_text(layout) == typed_declared(top) == want, f'typed_declared {layout!r}: want {want}')
        (top / LAYOUT_PATH).unlink()
        need(not typed_declared(top), 'typed_declared with no docs/layout.md')
        for text, want in ((f'a\n{LIGHT}\nb\n', True), (f'say {LIGHT}\n', False), ('a\n', False)):  # T-1401
            (top / AGENTS).write_text(text, encoding='utf-8')
            need(light(top) == contracts_declared(top) == typed_declared(top) == want, f'light {text!r}: want {want}')
        (top / AGENTS).write_text(f'{LIGHT}\n', encoding='utf-8')
        (top / LAYOUT_PATH).write_text('# Layout\n', encoding='utf-8')
        need(not light(top) and not contracts_declared(top) and not typed_declared(top), 'light beside a docs/layout.md')
        (top / AGENTS).unlink()
        (top / LAYOUT_PATH).unlink()
        # T-0996: router_target reads legacy AGENTS.md values through the sibling CONTEXT.md
        (state / 'messages').mkdir()
        (state / 'CONTEXT.md').write_text('# r\n', encoding='utf-8')
        (state / 'messages' / 'CONTEXT.md').write_text('# m\n', encoding='utf-8')
        need(router_target(top, '.sdlc/AGENTS.md') == state / 'CONTEXT.md', 'router_target .sdlc/AGENTS.md')
        need(router_target(top, '.sdlc/messages/AGENTS.md') == state / 'messages' / 'CONTEXT.md',
             'router_target messages/AGENTS.md')
        need(router_target(top, '.sdlc/CONTEXT.md') == state / 'CONTEXT.md', 'router_target CONTEXT.md')
        need(router_target(top, 'x/AGENTS.md') == top / 'x' / 'AGENTS.md', 'router_target with no sibling')
        (state / 'AGENTS.md').write_text('# legacy\n', encoding='utf-8')
        need(router_target(top, '.sdlc/AGENTS.md') == state / 'AGENTS.md', 'router_target prefers an existing file')
        for f in (state / 'AGENTS.md', state / 'CONTEXT.md', state / 'messages' / 'CONTEXT.md'):
            f.unlink()
        (state / 'messages').rmdir()
        need(resolve(state, 'work_root: docs/work\n').router == state / 'AGENTS.md', 'no docs/layout.md: AGENTS.md')
        need(resolve(state, 'work_root: docs/work/  # moved\nlayout: flat\n') == r, 'trailing slash, comment, flat')
        need(resolve(state, '# work_root: docs/work\n').tickets == state, 'a commented work_root line is no line')

        # no work_root line: every path exactly as tickets.layout_paths gave them before T-0621
        flat = dict(layout='flat', tickets=state, roadmap=state / 'roadmap.md', notes=state / 'notes.md',
                    work=state, nested=False)
        nested = dict(flat, tickets=state / 'tickets', nested=True)
        topics = dict(layout='topics', tickets=state / 'tickets', roadmap=state / 'tickets' / 'roadmap.md',
                      notes=state / 'notes' / 'notes.md', work=state / 'work', nested=True)
        for text, want in ((None, flat), ('', flat), ('layout: flat\n', flat), ('ticket_root: tickets\n', nested),
                           ('ticket_root: tickets\nlayout: flat\n', nested),
                           ('ticket_root: tickets  # nested\nlayout: topics\n', topics)):
            r = resolve(state, text)
            got = {k: getattr(r, k) for k in want}
            need(got == want, f'no work_root {text!r}: {got} != {want}')
            need((r.tasks, r.archive) == (want['work'], want['work'] / 'archive'), f'tasks/archive {text!r}')
            need((r.evals, r.proposals, r.fleet, r.runtime)
                 == (state / 'evals', state / 'proposals', state / 'fleet.json', state / 'runtime'),
                 f'state records {text!r}')

        # refusals, before anything is written
        for text, msg in (('work_root: .sdlc/x\n', 'under .sdlc'), ('work_root: .sdlc\n', 'the state root'),
                          ('work_root: ../x\n', '..'), ('work_root: docs/../../x\n', 'inner ..'),
                          ('work_root: /tmp/x\n', 'absolute'), ('work_root: .\n', 'the top'),
                          ('work_root:\n', 'empty'), ('work_root: docs/work\nwork_root: docs/other\n', 'two values'),
                          ('work_root: docs/work\nticket_root: tickets\n', 'beside ticket_root: tickets'),
                          ('work_root: docs/work\nlayout: topics\n', 'beside layout: topics'),
                          ('ticket_root: other\n', 'bad ticket_root'), ('layout: deep\n', 'bad layout'),
                          ('layout: flat\nlayout: topics\n', 'two layouts'), ('layout: topics\n', 'topics alone')):
            refuses(text, msg)
        need(not any(state.iterdir()), 'a refusal wrote something')

        # tickets.py delegates: same paths, same Fail
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        import roots as module  # the imported module, not __main__, is the one tickets.py sees
        import tickets
        need(tickets.Fail is module.Fail, 'tickets.Fail is not roots.Fail')
        (state / 'config').write_text('work_root: docs/work\n', encoding='utf-8')
        need(tickets.ticket_dir(state) == w, f'tickets.ticket_dir {tickets.ticket_dir(state)}')
        need(tuple(tickets.layout_paths(state)) == ('flat', w, w / 'ROADMAP.md', w / 'NOTES.md', w),
             f'tickets.layout_paths {tickets.layout_paths(state)}')
        (state / 'config').write_text('ticket_root: tickets\nlayout: deep\n', encoding='utf-8')
        need(tickets.ticket_dir(state) == state / 'tickets', 'ticket_dir must not read the layout line')

        # another tree or branch from its own config text
        r = resolve_text(top.parent / 'lane', '.sdlc', 'work_root: docs/work\n')
        need(r.tickets == top.parent / 'lane' / 'docs' / 'work' and r.state == top.parent / 'lane' / '.sdlc',
             f'resolve_text {r}')
        need(resolve_text(top, '.sdlc', 'ticket_root: tickets') == resolve(state, 'ticket_root: tickets'),
             'resolve_text matches resolve')
        need(resolve_text(pathlib.Path('.'), '.sdlc', 'work_root: docs/work').tickets == pathlib.Path('docs/work'),
             'resolve_text on a relative top')

        # state_of and record_prefixes
        (state / 'config').write_text('work_root: docs/work\n', encoding='utf-8')
        need(state_of(state / 'runtime' / 'tasks' / 'x') == state, 'state_of rule 1')
        need(state_of(w / '0001-a' / 'handoff.md') == state, 'state_of rule 2')
        need(state_of(w) == state, 'state_of rule 2 on the work root itself')
        need(state_of(top / 'docs' / 'other') is None, 'state_of rule 3 outside the work root')
        need(record_prefixes(top) == ('.sdlc/', 'docs/work/'), f'record_prefixes {record_prefixes(top)}')
        (state / 'config').write_text('layout: flat\n', encoding='utf-8')
        need(state_of(w / '0001-a') is None, 'state_of without work_root')
        need(record_prefixes(top) == ('.sdlc/',), 'record_prefixes without work_root')

    notes_cases(need)
    if shutil.which('git'):
        monthly_lanes(need)
        monthly_layouts(need)
    fails += settings_cases()
    for f in fails:
        print(f'FAIL: {f}', file=sys.stderr)
    print('roots selftest: ' + ('FAIL' if fails else 'ok'))
    return 1 if fails else 0


A, Z = '<!-- sdlc:settings:start -->\n', '<!-- sdlc:settings:end -->\n'
# (what, the root AGENTS.md, .sdlc/config, the settings read, or how the Broken starts after the folder)
BLOCKS = (
    ('no AGENTS.md', None, 'claim_days: 3\n', 'claim_days: 3\n'),
    ('no settings', None, None, None),
    ('an AGENTS.md without a block', '# Rules\nsdlc:settings:start\nclaim_days: 4\n', 'claim_days: 3\n', 'claim_days: 3\n'),
    ('an unknown key in the file only', '# Rules\n', 'claim_day: 3\n', 'claim_day: 3\n'),
    ('a block', f'claim_days: 9\n{A}# note\n\n## Heading\n  claim_days: 3\n{Z}claim_days: 9\n', None, '# note\n\n## Heading\n  claim_days: 3\n'),
    ('an empty block', A + Z, None, ''),
    ('markers with space around them', f'  {A[:-1]} \nclaim_days: 3\n\t{Z}', None, 'claim_days: 3\n'),
    ('a marker after a byte order mark', f'\ufeff{A}claim_days: 3\n{Z}', None, 'claim_days: 3\n'),
    ('no end of the last line', f'{A}claim_days: 3\n{Z[:-1]}', None, 'claim_days: 3\n'),
    ('Windows line ends', f'{A}claim_days: 3\n{Z}'.replace('\n', '\r\n'), None, 'claim_days: 3\r\n'),
    ('a marker inside a sentence', f'Write `{A[:-1]}` first.\n', 'claim_days: 3\n', 'claim_days: 3\n'),
    ('a block in an open code fence', f'```\n{A}claim_days: 3\n{Z}', None, 'claim_days: 3\n'),
    ('only a start marker', f'x\n{A}claim_days: 3\n', None, 'AGENTS.md:2: the settings block has only this marker'),
    ('only an end marker', f'x\n\n{Z}', None, 'AGENTS.md:3: the settings block has only this marker'),
    ('only an end marker, with a file', f'x\n{Z}', 'claim_days: 3\n', 'AGENTS.md:2: the settings block has only this marker'),
    ('the end first', f'{Z}{A}', None, 'AGENTS.md:1: the end marker of the settings block is before its start marker'),
    ('two starts', f'{A}{A}{Z}', None, 'AGENTS.md:2: a second settings block, the first marker is on line 1'),
    ('two ends', f'{A}{Z}{Z}', None, 'AGENTS.md:3: a second settings block, the first marker is on line 2'),
    ('two blocks', f'{A}{Z}{A}{Z}', None, 'AGENTS.md:3: a second settings block, the first marker is on line 1'),
    ('a start with a version', f'<!-- sdlc:settings:start v1 -->\n{Z}', None, 'AGENTS.md:1: <!-- sdlc:settings:start v1 --> is no marker'),
    ('an end with a typing mistake', f'{A}<!--sdlc:settings:ends -->\n', None, 'AGENTS.md:2: <!--sdlc:settings:ends --> is no marker'),
    ('an unknown key', f'{A}\nclaim_day: 3\n{Z}', None, 'AGENTS.md:3: `claim_day:` is no setting that this plugin version knows'),
    ('a line without a key', f'{A}claim days\n{Z}', None, 'AGENTS.md:2: `claim days` is no setting: write `key: value`'),
    ('a list mark before a key', f'{A}- claim_days: 3\n{Z}', None, 'AGENTS.md:2: `- claim_days: 3` is no setting'),
    ('no value', f'{A}claim_days:\n{Z}', None, 'AGENTS.md:2: cannot read the value of `claim_days:`'),
    ('a bad value', f'{A}claim_days: 3\nclaim_days: soon\n{Z}', None, 'AGENTS.md:3: cannot read the value of `claim_days: soon`'),
    ('a byte that is no UTF-8 in a value', f'{A}land_gate: a\udcff\n{Z}', None, 'AGENTS.md:2: cannot read the value of'),
    ('a byte that is no UTF-8 around the block', f'\udcff\n{A}claim_days: 3\n{Z}', None, 'claim_days: 3\n'),
    ('a work root that leaves the repository', f'{A}work_root: ../x\n{Z}', None, 'AGENTS.md:2: '),
    ('a work root that leaves the repository after another line', f'{A}layout: flat\nwork_root: ../x\n{Z}', None, 'AGENTS.md:3: '),
    ('two work roots', f'{A}\nwork_root: a\nwork_root: b\n{Z}', None, 'AGENTS.md:3: '),
    ('a layout without its ticket root', f'{A}claim_days: 3\nlayout: topics\n{Z}', None, 'AGENTS.md:3: '),
    ('settings in both places', f'x\n{A}claim_days: 3\n{Z}', '# x\n\nclaim_days: 3\n', '.sdlc/config:3: `claim_days: 3` is a second place for settings'),
    ('settings in the file beside an empty block', A + Z, 'claim_days: 3\n', '.sdlc/config:1: `claim_days: 3` is a second place for settings'),
    ('an unknown key in the file beside a block', A + Z, 'claim_day: 3\n', '.sdlc/config:1: `claim_day: 3` is a second place for settings'),
    ('only plugin_min in the file', f'{A}claim_days: 3\n{Z}', '# x\n\n plugin_min: 1.2\n', 'claim_days: 3\n'),
    ('an empty file beside a block', f'{A}claim_days: 3\n{Z}', '', 'claim_days: 3\n'),
)
# a value each key takes, and one it does not ('' for a key that takes any text)
VALUES = '''
work_root: docs/work  # why | /tmp
ticket_root: tickets | other
layout: flat | deep
ticket_folders: numbered | yes
ticket_store: github | gitlab
ticket_repo: a/b-c.d | a
issue_labels: on | yes
claim_days: 3  # why | three
tickets_cmd: ./t --x '#1' |
areas: ui, api | # none
citation_skip: gen/* x/** | # none
rewrite_skip: cold/* | # none
top_level_allow: x* y | # none
external_branch: feat/x | # none
hash_bound: gen/** | # none
merge_union: log/** | # none
merge_union_gate: python3 a.py | # none
light_scope: src/** | # none
merge_gate: light | heavy
profile: inner-loop | fast
local_gate: make quick | # none
full_gate: make test | # none
pre_verify_role: ui-designer L1 | ui-designer
pre_verify_paths: src/** | # none
risky_paths: src/auth/** | # none
changelog: fragments | file
report_target: a/b | # none
verifier_scope: diff  # why | all
tests_gate: pilot | on
gate_receipts: off | no
plugin_min: 1.21.0 | latest
worktree_root: ../x y | ../x # why
lanes_root: ../lanes | ../x # why
lane_into: main | main # why
lane_setup: npm ci # here |
lane_ports: 3000 - 3100 | 3100-3000
lane_stale_days: 1.5 | 2 # why
lane_min_age_hours: 4 | -4
lane_keep: a b | a # why
lane_names: x-*, y | x # why
lane_sweep: off | off # why
land_gate: bash -c 'x # y' |
gate_files: check.sh a/** | a # why
gate_prompts: probes.json other.json | ../outside
factory: main | the main one
lane_landing: local | remote
lane_generated: docs/INDEX.md | a # why
lane_regenerate: python3 a.py |
lane_after_land: ./a |
lane_disposable: node_modules | a # why
standalone_prefix: solo- | a b
write_areas: on | on # why
max_writers: 2 | 0
shared_paths: changelog.d/** a.md | /etc/x
area: app alone src/** | app
report.late_failure_ratio: 0.5 | half
report.late_failure_min_minutes: 5 | five
report.trivial_failure_minutes: 5 | five
report.rework_rounds: 5 | five
report.peak_context_pct: 5 | five
report.context_window_tokens: 5 | five
report.compactions: 5 | five
report.re_reads: 5 | five
report.read_to_use: 5 | five
report.exploration: 5 | five
report.workaround_chain: 5 | five
report.retries: 9 | 9 # why
report.noisy_output_tokens: 5 | five
report.stall_minutes: 5 | five
report.gate_wait_minutes: 5 | five
'''
PATHS = ('/etc/x', '../x', 'a/../../x', 'a/..', '.git/x', '.', 'a # why', '')  # what shared_paths: and area: refuse


def settings_cases():
    """What is wrong with the settings block (T-1337): BLOCKS, VALUES, which AGENTS.md counts, and what writing and copying leave."""
    import tempfile
    fails = []

    def need(ok, msg):
        if not ok:
            fails.append(msg)

    def put(top, agents, config):
        (top / '.sdlc').mkdir(parents=True, exist_ok=True)
        for path, text in ((top / AGENTS, agents), (top / '.sdlc' / 'config', config)):
            if text is not None:
                path.write_bytes(text.encode('utf-8', 'surrogateescape'))
        return top / '.sdlc'

    def read(state, top):
        try:
            return read_config(state)
        except Broken as e:
            return str(e).replace(f'{top}/', '')

    with tempfile.TemporaryDirectory(prefix='roots-settings-') as td:
        base = pathlib.Path(td).resolve()
        for i, (what, agents, config, want) in enumerate(BLOCKS):
            state = put(base / f'b{i}', agents, config)
            got = read(state, base / f'b{i}')
            need(got == want or bool(want) and want.startswith(('AGENTS.md:', '.sdlc/config:')) and (got or '').startswith(want), f'{what}: {got!r}, wanted {want!r}')
        rows = [x.split(' |') for x in VALUES.split('\n') if x]
        need([x.split(':')[0] for x, _ in rows] == list(KEYS), 'VALUES has other keys than KEYS')
        bad = [f"{key}: {x}{p}" for key, x in (('shared_paths', ''), ('area', 'app '), ('area', 'app alone ')) for p in PATHS] + ['area: alone a/**', 'area: a.b c/**', 'lane_ports: 3000']
        for line, ok in [(x, True) for x, _ in rows] + [(f'{x.split(":")[0]}:{no}', False) for x, no in rows if no] + [(x, False) for x in bad]:
            try:
                settings_text(A + line + '\n' + Z, None)
                got = True
            except Broken as e:
                got = False
                need(str(e).startswith('AGENTS.md:2: '), f'{line}: {e}')
            need(got == ok, f'the value of `{line}` is {"taken" if got else "refused"}')

        # which AGENTS.md counts: only the one at the top of the repository, beside a folder named .sdlc
        top = base / 'which'
        (top / '.git').mkdir(parents=True)
        block = f'{A}claim_days: 3\nwork_root: docs/work\n{Z}'
        need(read_config(put(top / 'sub', block, 'claim_days: 5\n')) == 'claim_days: 5\n', 'an AGENTS.md in a subfolder counts')
        need(read_config(put(top / 'broken', A, None)) is None, 'a broken block in a subfolder is not left alone')
        need(settings_path(top / 'sub' / '.sdlc') == top / 'sub' / '.sdlc' / 'config', 'settings_path in a subfolder')
        state = put(top, block, None)
        need(settings_path(state) == top / AGENTS and read_config(state).startswith('claim_days: 3'), 'the AGENTS.md at the top does not count')
        (top / 'inner' / '.git').mkdir(parents=True)
        need(read_config(put(top / 'inner', f'{A}claim_days: 7\n{Z}', None)) == 'claim_days: 7\n', 'the AGENTS.md at the top of a repository inside another does not count')
        (top / 'other').mkdir()
        need(read_config(top / 'other') is None and settings_path(top / 'other') == top / 'other' / 'config', 'a state folder with another name has the block')
        cwd = os.getcwd()
        try:
            os.chdir(top)
            need(settings_path('.sdlc') == pathlib.Path(AGENTS), f'a relative state root: {settings_path(".sdlc")}')
            os.chdir(state)
            need(settings_path('.') == top / AGENTS, f'the state root as `.`: {settings_path(".")}')
        finally:
            os.chdir(cwd)

        # state_of, also without a .sdlc folder
        for top in (top, base / 'new'):
            top.mkdir(exist_ok=True)
            (top / AGENTS).write_text(block)
            need(state_of(top / 'docs' / 'work' / 'x') == top / '.sdlc', f'state_of with the block in {top.name}')
            need(state_of(top / 'docs' / 'y') is None, f'state_of outside the work root in {top.name}')
        (top / AGENTS).write_text(A)
        try:
            need(False, f'state_of with a broken block: {state_of(top / "docs" / "work" / "x")}')
        except Broken:
            pass

        # writing: every byte around the settings stays
        for nl in ('\n', '\r\n'):
            before, after = f'\udcff text{nl}{nl}{A[:-1]}{nl}', f'{Z[:-1]}{nl}more'
            top = base / f'write{len(nl)}'
            state = put(top, f'{before}claim_days: 3{nl}{after}', 'plugin_min: 1.0\n')
            write_config(state, 'claim_days: 4\nwrite_areas: on\n')
            need((top / AGENTS).read_bytes().decode('utf-8', 'surrogateescape') == f'{before}claim_days: 4{nl}write_areas: on{nl}{after}', f'write_config with {nl!r}')
            write_config(state, read_config(state))
            need((top / AGENTS).read_bytes().decode('utf-8', 'surrogateescape') == f'{before}claim_days: 4{nl}write_areas: on{nl}{after}', f'write_config of what it read with {nl!r}')
            need((state / 'config').read_text() == 'plugin_min: 1.0\n', 'write_config changed the file beside the block')
        state = put(base / 'file', '# Rules\n', None)
        write_config(state, 'claim_days: 4\n')
        need((state / 'config').read_text() == 'claim_days: 4\n' and (base / 'file' / AGENTS).read_text() == '# Rules\n', 'write_config without a block')

        # copying to another worktree
        for name, agents, config in (('block', block, 'plugin_min: 1.0\n'), ('old', '# Rules\n', 'claim_days: 3\n')):
            state, there = put(base / f'from-{name}', agents, config), put(base / f'to-{name}', None, None)
            copy_config(state, there)
            need(read_config(there) == read_config(state) and (there / 'config').read_text() == config, f'copy_config with {name}')
            need((there.parent / AGENTS).exists() == (name == 'block'), f'copy_config with {name} gives an AGENTS.md without settings')
            (there / 'config').write_text('# own\n')
            (there.parent / AGENTS).write_text('# own\n')
            copy_config(state, there)
            need((there / 'config').read_text() == (there.parent / AGENTS).read_text() == '# own\n', f'copy_config with {name} replaces a file')
        state, below = put(base / 'from-new', block, None), put(base / 'which' / 'sub2', None, None)
        copy_config(state, below)
        need(not any(below.parent.glob('*.md')) and not any(below.iterdir()), 'copy_config writes into a subfolder, or a file that is not there')
        state = put(base / 'from-old', '# Rules\n', 'claim_days: 3\n')
        copy_config(state, base / 'nowhere' / '.sdlc')
        need(not (base / 'nowhere').exists(), 'copy_config makes a folder')

        # the state folder of a project that has nothing of it in git (T-1338)
        typed = '# Layout\n\n## Folder contracts\n\n- CONTEXT.md\n\n## Typed folder files\n\n- INDEX.md\n- INSTRUCTIONS.md\n- CONTRIBUTING.md\n'
        work = block
        for name, agents, config, layout, local in (
                ('new', work, None, typed, True), ('new with a plugin_min line', work, 'plugin_min: 1.0\n', typed, True),
                ('old file', '# Rules\n', 'work_root: docs/work\n', typed, False), ('no work_root', A + 'claim_days: 3\n' + Z, None, typed, False),
                ('not typed', work, None, '# Layout\n', False), ('no layout', work, None, None, False)):
            top = base / ('state-' + name.replace(' ', '-'))
            state = put(top, agents, config)
            if layout is not None:
                (top / 'docs').mkdir()
                (top / 'docs' / 'layout.md').write_text(layout)
            need(local_state(state) == local, f'local_state, {name}')
            need(ledgers(state) == ([ticket_dir(state) / 'gate-ledger.jsonl'] if local else []) + [state / 'gate-ledger.jsonl'], f'ledgers, {name}: {ledgers(state)}')
            files = {AGENTS: agents, config_file('.sdlc').as_posix(): config, LAYOUT_PATH: layout}
            need(ledger_at(files.get) == ledgers(state)[0].relative_to(top).as_posix(), f'ledger at commit, {name}')
            need(place(state) == ('.sdlc/config' if name == 'old file' else 'the settings block of AGENTS.md'), f'place, {name}: {place(state)}')
            if config is None:
                state.rmdir()
            need(in_use(state), f'in_use, {name}')
            made = make(state / 'runtime' / 'x')
            ignore = state / '.gitignore'
            need(made == state / 'runtime' / 'x' and made.is_dir() and ignore.exists() == local and (not local or ignore.read_text() == '*\n'), f'make, {name}')
            ignore.write_text('mine\n')
            make(state / 'y')
            need(ignore.read_text() == 'mine\n', f'make, {name}: it replaces a .gitignore')
        top = base / 'state-none'
        need(not in_use(top / '.sdlc'), 'in_use with nothing there')
        need(make(top / 'x' / 'y').is_dir() and not list(top.rglob('.gitignore')), 'make outside a state folder')
        need(in_use(put(base / 'state-folder-only', None, None)), 'in_use with the folder alone')
        was = os.getcwd()
        try:
            os.chdir(str(base / 'state-new' / '.sdlc'))
            os.unlink('.gitignore')
            make('z')
            need(pathlib.Path('.gitignore').is_file(), 'make with a path from inside the state folder')
        finally:
            os.chdir(was)
        for name, text in (('a layout that cannot be read', work), ('a block that cannot be used', A + 'claim_days: 3\n')):
            state = put(base / f'state-{name.replace(" ", "-")}', text, None)
            (state.parent / 'docs').mkdir()
            (state.parent / 'docs' / 'layout.md').write_text(typed)
            if text == work:
                if os.geteuid() == 0:  # root reads it all the same
                    continue
                (state.parent / 'docs' / 'layout.md').chmod(0)
            state.rmdir()
            need(in_use(state) and make(state / 'x').is_dir() and not (state / '.gitignore').exists(), f'settings that cannot be read, {name}')

        # files that cannot be read
        for name, path in (('AGENTS.md', AGENTS), ('the old file', '.sdlc/config')):
            top = base / f'locked-{path[0]}'
            state = put(top, block, 'plugin_min: 1.0\n')
            (top / path).chmod(0)
            if not os.access(top / path, os.R_OK):  # root reads it
                need(read(state, top).startswith(f'{path}: cannot be read'), f'{name} is locked: {read(state, top)}')
            (top / path).chmod(0o600)
        state = put(base / 'garbled', block, None)
        (state / 'config').write_bytes(b'\xff\n')
        need(read(state, base / 'garbled').startswith('.sdlc/config: cannot be read'), 'the old file is no text')
    return fails


def main(argv):
    if argv[:1] == ['selftest']:
        return selftest()
    if argv[:1] == ['split-notes']:
        import argparse
        parser = argparse.ArgumentParser(prog='roots.py split-notes', description=split_notes.__doc__)
        parser.add_argument('--root', default='.sdlc')
        parser.add_argument('--apply', action='store_true')
        args = parser.parse_args(argv[1:])
        try:
            print(split_notes(resolve(pathlib.Path(args.root).absolute()), args.apply))
        except (Fail, OSError, UnicodeError) as e:
            print(f'roots.py: {e}', file=sys.stderr)
            return 1
        return 0
    if argv[:1] == ['paths']:
        rest = argv[1:]
        root = '.sdlc'
        if rest[:1] == ['--root'] and len(rest) == 2:
            root = rest[1]
        elif rest:
            print(__doc__.split('\n\n')[1], file=sys.stderr)
            return 2
        try:
            r = resolve(pathlib.Path(root).resolve())
        except Fail as e:
            print(f'roots.py: {e}', file=sys.stderr)
            return 1
        for k, v in r._asdict().items():
            print(f'{k}\t{v}')
        return 0
    if argv[:1] == ['make'] and len(argv) == 2:
        make(argv[1])
        return 0
    if argv[:1] == ['state-of'] and len(argv) == 2:
        try:
            state = state_of(argv[1])
        except (Fail, OSError, ValueError) as e:
            print(f'roots.py: {e}', file=sys.stderr)
            return 1
        print('' if state is None else state)
        return 0
    print(__doc__.split('\n\n')[1], file=sys.stderr)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
