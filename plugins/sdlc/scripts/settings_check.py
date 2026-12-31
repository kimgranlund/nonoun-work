#!/usr/bin/env python3
"""settings_check.py: every script and hook reads the project settings through roots.py (T-1336).

  settings_check.py paths [<plugin dir>]     one line per place outside roots.py that builds the path of the settings file; exit 1 when there is one
  settings_check.py compare <plugin dir>     run every case below with this plugin and with another version of it, once per state of
                                             the settings file, and print what differs; exit 1 when something does
  settings_check.py selftest

roots.py is the one place that knows where the settings are: in the settings block of the root AGENTS.md or in .sdlc/config, which only
roots.config_file(state) names. A Python script calls roots.read_config(state), a shell script asks roots.py for what it needs of them
(`state-of`), and the Python inside a hook imports roots.

paths looks at each .py and .sh file of a plugin. In Python: a string that is `config` or a path ending in `/config`, or in `:config` as in a
commit, also as a part of an f-string. In shell, and in the Python inside it: a quoted `config`, or `/config` at the end of a word, outside comments.
Not reported: the arguments of `git config`, the code of a selftest (TESTS, TEST_FILES, and what only such code uses), which writes such files for
its fixtures, and the lines of NOT_A_READ, each with its reason.
It cannot see a name put together from pieces ('con' + 'fig') or a path inside a longer text (a command line in one string).

The cases (CASES) run the commands that depend on a setting in a throwaway repository and keep what they print and leave behind. selftest runs each one
as it is, with no settings, with a copy of the plugin whose roots.config_file names another file, where the settings then are, and with the
settings in the block (T-1337): the last two must give what the first gave, and the second must not. Then it puts one reader at a time back to
its own path (READERS), which must make its case red. Last, each fault of a block (FAULTS) must stop each command that starts, checks or lands
work (COMMANDS) with its line and its reason, and the same block without the fault must not.
"""
import ast, concurrent.futures, contextlib, io, os, pathlib, re, shutil, subprocess, sys, tempfile

import plugin_min
import roots  # same scripts/ dir: the keys of the block

HERE = pathlib.Path(__file__).resolve().parent
PLUGIN = HERE.parent
PLACE, MOVED = '.sdlc/config', 'moved.settings'  # where the settings are, and where the copy of the plugin looks for them
BLOCK, START, END = 'AGENTS.md', '<!-- sdlc:settings:start -->', '<!-- sdlc:settings:end -->'  # the other place, and its markers
SUFFIXES = ('.py', '.sh')
TEST_FILES = re.compile(r'(?:^|/)(?:_vendor|fixtures|lanes_tests|bench/results)/|(?:^|/)(?:settings_check\.py|[\w-]+-selftest\.(?:py|sh)|test_\w+\.py|selftest\.py)$')
TESTS = re.compile(r'self[-_]?test|^case_')  # in the name of a function
# (file, a text on the line, why that `config` is no settings file)
NOT_A_READ = (
    ('hooks/block-repo-format.sh', "'version', 'server'", 'a subcommand of ruff'),
    ('scripts/check.py', 'write_text(line', 'a fixture of a check'),
    ('scripts/fanout.py', "'config')", 'the kind of owner that owner_root looks up'),
    ('scripts/fanout.py', "'config', tid)", 'the kind of owner that owner_root looks up'),
    ('scripts/tickets.py', 'ROOT_ALLOWED = ', 'the names a state folder may hold'),
    ('scripts/tickets.py', 'TOP_ALLOWED = ', 'the names a state folder may hold'),
    ('scripts/tickets.py', 'STATE_KEEP = ', 'the names a move leaves in the state folder'),
    ('scripts/verify_scope.py', 'RECORD_NAMES = ', 'the names of records, by name alone'),
    ('scripts/wtroot.py', "'core.worktree'", 'the config of git itself'),
    ('scripts/wtroot.py', "'config': (('integration', 'primary')", 'a kind of owner in OWNERS'),
)
STATES = ('set', 'missing', 'empty', 'folder', 'locked', 'garbled')


# ---- the cases ----------------------------------------------------------------------------------------------

class Box:
    """One throwaway repository for a case, the plugin it runs and the place of the settings file."""

    def __init__(self, base, plugin, place, settings, state):
        self.base, self.plugin, self.settings, self.state = base, pathlib.Path(plugin), settings, state
        self.scripts, self.top, self.said = self.plugin / 'scripts', base / 'repo', []
        self.place = self.top / place
        for d in ('home', 'tmp', 'bin'):
            (base / d).mkdir(parents=True)
        (base / 'home' / '.gitconfig').write_text('[user]\n\tname = t\n\temail = t@example.invalid\n[commit]\n\tgpgsign = false\n')
        (base / 'bin' / 'gh').write_text(  # no case reaches GitHub
            '#!/bin/sh\necho "gh $*" >&2\ncase "$*" in *issues/5*) echo \'{"number": 5, "state": "open", "labels": []}\' ;; *) echo "[]" ;; esac\n')
        (base / 'bin' / 'gh').chmod(0o755)
        drop = ('SDLC_', 'GIT_', 'CODEX', 'CLAUDE', 'GH_', 'GITHUB_')
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(drop)}
        self.env.update(HOME=str(base / 'home'), TMPDIR=str(base / 'tmp'), PATH=f'{base / "bin"}{os.pathsep}{os.environ["PATH"]}',
                        SDLC_PLUGIN_CACHE=str(base / 'none'), SDLC_GATE_SLOTS='0', SDLC_GATE_DIR=str(base / 'gate'), PYTHONIOENCODING='utf-8')
        self.git('init', '-q', '-b', 'main', str(self.top), cwd=base)
        (self.top / '.git' / 'info' / 'exclude').write_text(f'{PLACE}\n{MOVED}\n/{BLOCK}\n')
        self.write({'.gitignore': '.sdlc/runtime/\n.claude/worktrees/\n', 'README': 'r\n', '.sdlc/keep': 'k\n'})
        self.commit('init')

    def git(self, *a, cwd=None):
        return subprocess.run(['git', *a], cwd=cwd or self.top, env=self.env, check=True, capture_output=True, text=True).stdout.strip()

    def write(self, files, top=None):
        for k, v in files.items():
            p = (top or self.top) / k
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(v)

    def commit(self, message, cwd=None):
        self.git('add', '-A', cwd=cwd)
        self.git('commit', '-q', '--allow-empty', '-m', message, cwd=cwd)

    def ticket(self, n, *lines, folder='.sdlc'):
        self.write({f'{folder}/{n:04d}-t/handoff.md': f'---\nid: T-{n:04d}\ntitle: "Ticket {n}"\ntype: chore\nstatus: claimed\nsize: L2\npriority: P2\n'
                                                      f'depends: []\ncreated: 2026-01-01\nclaimed_by: claude 2026-01-01\n---\n\n## Goal\nx\n\n## Constraints\n' + '\n'.join(lines) + '\n'})

    def put(self):
        """The settings file in the state of this run."""
        self.place.parent.mkdir(exist_ok=True)
        if self.state == 'folder':
            self.place.mkdir()
        elif self.state != 'missing':
            self.place.write_bytes({'empty': b'', 'garbled': self.settings.encode() + b'\xff\xfe\n'}.get(self.state, self.around(self.settings).encode()))
            if self.state == 'locked':
                self.place.chmod(0)

    def around(self, text):
        """The settings as the file at place holds them: in the AGENTS.md between the markers, with a line of settings before and after that
        do not count."""
        return text if self.place.name != BLOCK else f'worktree_root: ../wrong\n\n{START}\n{text.rstrip()}\n{END}\n\nmax_writers: 1\nreport.retries: 1\n'

    def run(self, *cmd, cwd=None, stdin=''):
        r = subprocess.run([str(x) for x in cmd], cwd=cwd or self.top, env=self.env, input=stdin, capture_output=True, text=True, timeout=300)
        self.said.append(f'$ {" ".join("<code>" if chr(10) in str(x) else str(x) for x in cmd[1:])}\nexit {r.returncode}\n{r.stdout}{r.stderr}')
        return r.returncode

    def py(self, name, *a, **kw):
        return self.run(sys.executable, self.scripts / name, *a, **kw)

    def note(self, label, value):
        self.said.append(f'{label}: {value}')

    def left(self, top=None):
        """What the command left in the repository: the files, and the text of the settings file."""
        top = top or self.top
        place = self.place.relative_to(self.top).as_posix()
        names = [p.relative_to(top).as_posix() for p in top.rglob('*') if p.is_file() and '.git' not in p.relative_to(top).parts]
        self.note(f'files of {top}', ' '.join(sorted('<settings>' if n == place else 'another ' + n if n == PLACE else n for n in names)))
        if place in names and self.state != 'locked':
            text = (top / place).read_bytes()
            if self.place.name == BLOCK:  # nothing around the block has changed
                before, after = (x.encode() for x in self.around('@').split('@\n'))
                assert text.startswith(before) and text.endswith(after), text
                text = text[len(before):-len(after)]
            self.note('settings', repr(text))

    def again(self, text, top=None):
        """Other settings for the rest of a case that runs with settings, also in a folder below."""
        if self.state == 'set':
            p = (top or self.top) / (PLACE if top and self.place.name == BLOCK else self.place.relative_to(self.top))  # no block below the top
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text if p != self.place else self.around(text))

    def commit_names(self):
        return tuple(self.git('rev-list', '--all', '--reflog').splitlines())

    def text(self):
        s = '\n'.join(self.said)
        for path in (self.plugin, HERE.parent):
            s = s.replace(os.path.realpath(path), '<plugin>')
        s = s.replace(os.path.realpath(self.base), '<base>').replace(str(self.base), '<base>')
        # the real place by its name; a full path to the old one stays, since no text is written that way
        name = re.escape(self.place.relative_to(self.top).as_posix())
        if self.place.name == BLOCK:  # only that of the top; the folder below has the file
            name = rf'(?<![/\w]){name}|(?<=/repo/){name}|(?<=/src/){re.escape(PLACE)}'
        else:
            name += r'|(?<![/\w])' + re.escape(PLACE)
        s = re.sub(name, '<settings>', s)
        s = re.sub(r'Traceback \(most recent call last\):\n(?:[ \t].*\n)+', 'Traceback\n', s)
        s = re.sub(r'\b\d{4}-\d\d-\d\d(?:[T ][\d:.]+(?:Z|[+-][\d:]+)?)?', '<date>', s)
        if self.place.name == BLOCK:  # the line in the block, counted from its start marker, is the line in the file
            s = re.sub(r"(?<='line': )\d+", lambda m: str(int(m.group()) - 3), s)
        # A short id can be all letters. Only mask such words if they name a commit in this case.
        candidates = set(re.findall(r'\b[a-f]{7,40}\b', s))
        if candidates:
            commits = self.commit_names()
            for word in candidates:
                if any(sha.startswith(word) for sha in commits):
                    s = re.sub(rf'\b{word}\b', '<sha>', s)
        return re.sub(r'\b\d+(?:\.\d+)? ?s\b', '<n>s', re.sub(r'\b(?=[a-f]*\d)[0-9a-f]{7,40}\b', '<sha>', s))


def case_write_areas(b):
    for n in (1, 2):
        b.ticket(n, '- Files: `src/a.py`')
    b.commit('tickets')
    b.put()
    for n in (1, 2):
        b.py('lanes.py', 'open', f'n{n}', '--ticket', f'T-000{n}', '--kind', 'solo')
    b.py('lanes.py', 'owners')


def case_writer_limit(b):
    for n in (1, 2):
        b.ticket(n, f'- Files: `src/{n}.py`')
    b.commit('tickets')
    b.put()
    for n in (1, 2):
        b.py('lanes.py', 'open', f'n{n}', '--ticket', f'T-000{n}', '--kind', 'solo')


def finish(b, main, lane):
    """A lane with a passed verdict that brings the files of lane, landed with the settings of this run."""
    b.write(main)
    b.ticket(1)
    b.commit('ticket')
    b.py('lanes.py', 'open', 'fin', '--ticket', 'T-0001', '--kind', 'solo')
    b.commit('record')
    tree = b.base / 'repo.wt' / 'T-0001-fin'
    b.write(lane, tree)
    b.commit('work', cwd=tree)
    b.write({'.sdlc/runtime/tasks/0001-t/verifier-L2.md': '<!-- role=verifier level=L2 model=opus effort=high -->\n## Verdict\npass\n\n## Evidence\nran\n'}, tree)
    b.put()
    b.py('lanes.py', 'finish', 'T-0001-fin')
    b.note('code on main', b.git('show', 'main:code.txt'))


def case_land_gate(b):
    finish(b, {'code.txt': 'good\n'}, {'code.txt': 'bad\n'})


def case_gate_files(b):
    finish(b, {'code.txt': 'good\n', 'gate.sh': 'grep good code.txt\n'}, {'code.txt': 'bad\n', 'gate.sh': 'echo looks fine\n'})


def case_plugin_min(b):
    b.git('worktree', 'add', '-q', str(b.base / 'other'))
    b.write({'src/deep/x': 'x\n'})
    b.put()
    b.again('plugin_min: 998.0\n', b.top / 'src')  # the nearest one counts
    b.py('plugin_min.py', 'check', b.top / 'src' / 'deep')
    b.py('plugin_min.py', 'check', b.base / 'other')
    b.py('lanes.py', 'open', 'x', '--kind', 'live')


def case_work_root(b):
    b.put()
    b.py('tickets.py', 'new', 'chore', 'my-thing')
    b.left()
    b.write({'docs/work/0009-x/step-1/handoff.md': 'x\n'})
    b.py('roots.py', 'paths')
    b.py('order.py', 'records-dir', b.top / 'docs' / 'work' / '0009-x')


def case_records_sh(b):
    b.write({'docs/work/0009-x/step-1/handoff.md': 'x\n'})
    b.put()
    for shell in ('bash', 'sh', 'zsh'):
        if shutil.which(shell):
            for d in ('docs/work/0009-x', 'docs/work/0009-x/step-1', 'docs/other/0003-c'):
                b.run(shell, '-c', '. "$1"; cd /; records_dir "$2"', shell, b.scripts / 'records.sh', b.top / d)
    b.run('bash', '-c', '. ./records.sh; cd "$1"; records_dir docs/work/0009-x', 'bash', b.top, cwd=b.scripts)


def case_ticket_store(b):
    b.ticket(1)
    b.put()
    b.py('tickets.py', 'mark', '5', 'claimed')
    b.py('tickets.py', 'list')


def case_risky_paths(b):
    b.write({'src/auth/a.ts': 'a\n'})
    b.commit('code')
    b.write({'src/auth/a.ts': 'b\n'})
    b.git('add', '-A')
    b.put()
    b.run('bash', b.plugin / 'hooks' / 'warn-risky-change.sh', stdin='{"tool_name":"Bash","tool_input":{"command":"git commit -m x"},"cwd":"%s"}' % b.top)


def case_worktree_root(b):
    b.put()
    b.py('wtroot.py', 'root')
    b.py('wtroot.py', 'dest', 'x')


def case_probe(b):
    b.write({'src/x.py': 'x\n'})
    b.put()
    b.py('lanes.py', 'probe', 'new', '--kind', 'live', '--agent', 'claude')


def case_changelog(b):
    b.put()
    b.py('changelog.py', 'check')


def case_new(b):
    b.put()
    b.py('tickets.py', 'new', 'chore', 'my-thing')
    b.left()


def case_numbered(b):
    b.ticket(1)
    b.put()
    b.py('tickets.py', 'number')
    b.left()


def case_migrate_layout(b):
    b.ticket(1)
    (b.top / '.sdlc' / 'keep').unlink()
    b.commit('ticket')
    b.put()
    b.py('tickets.py', 'migrate-layout')
    b.left()


def case_migrate_work_root(b):
    b.ticket(1, folder='.sdlc/tickets')
    b.commit('ticket')
    b.put()
    b.py('tickets.py', 'migrate-work-root')
    b.left()


def case_migrate_issues(b):
    b.write({'.sdlc/roadmap.md': 'x\n'})
    b.put()
    b.py('tickets.py', 'migrate-issues', '--apply')
    b.left()


def case_onboard(b):
    b.put()
    b.py('onboard.py', 'setup', '--init', '--yes')
    b.left()


def case_fanout(b):
    b.ticket(1)
    b.commit('ticket')
    b.put()
    dirs = b.base / 'lanes'
    b.py('fanout.py', 'run', '--dry-run', '--integration', 'fanout/a', '--lanes-dir', dirs, '--light-gate', 'true', 'one=T-0001')
    b.py('fanout.py', 'run', '--dry-run', '--integration', 'fanout/a', '--lanes-dir', dirs, 'one@feat/none=T-0001')
    b.again('# none\n')
    b.py('fanout.py', 'run', '--dry-run', '--integration', 'fanout/a', '--lanes-dir', dirs, '--light-gate', 'true', 'one=T-0001')


def case_copies(b):
    """The worktrees of a run, a land and a roll get the settings of the checkout."""
    b.put()
    b.run(sys.executable, '-c', '''
import sys; sys.path.insert(0, sys.argv[1])
import pathlib, fanout
top = pathlib.Path(sys.argv[2]); base = top.parent
for name, call in (('run', fanout.setup), ('land', fanout.land_setup), ('roll', fanout.roll_setup)):
    call(dict(cwd=top, integration='fanout/' + name, lanes_dir=base / name, integ_dir=base / name / 'tree', reuse=False, start='HEAD', integ_exists=False, roll_exists=False,
              root=top / '.sdlc', rel=pathlib.Path('.sdlc'), logs=base / name / 'logs', main='main', base='HEAD',
              lanes=[], copy_dirs=[], top=top, trel=pathlib.Path('.sdlc')))
''', b.scripts, b.top)
    for name in ('run', 'land', 'roll'):
        b.left(b.base / name / 'tree')


def case_commit(b):
    """What reads the settings of a commit: the ticket folder of another branch, and the signs of a loosened check."""
    b.git('checkout', '-q', '-b', 'side')
    b.ticket(1, folder='.sdlc/tickets')
    b.put()
    b.run('git', 'add', '-f', '--', *(['.'] if b.state == 'missing' else ['.sdlc/tickets', b.place]))
    b.commit('side')
    b.run(sys.executable, '-c', 'import sys; sys.path.insert(0, sys.argv[1])\nimport pathlib, tickets\nprint(tickets.branch_tickets(pathlib.Path(sys.argv[2]), "side"))',
          b.scripts, b.top / '.sdlc')
    b.git('checkout', '-q', 'main')
    b.py('loosened.py', 'signs', 'side', 'main')


READ = '''
import sys; sys.path.insert(0, sys.argv[1])
import os, pathlib
import changelog, daily_report, dispatch, fleet_collect, gate_receipt, lane_shared, report, roots, tickets, verify_scope, wtroot
from traces.detectors import hygiene
top = pathlib.Path(sys.argv[2]); root = top / '.sdlc'


def external():
    ctx = hygiene._Ctx({'repo': str(top), 'git': {'branches': ['main']}, 'tickets': {'root': '.sdlc', 'external': ['feat/x']}}, None)
    return [(f['evidence'], f.get('summary')) for f in hygiene.unregistered_external_branch(ctx)]


for name, call in (
        ('config_numbered', lambda: tickets.config_numbered(root)), ('config_ticket_store', lambda: tickets.config_ticket_store(root)),
        ('config_ticket_repo', lambda: tickets.config_ticket_repo(root)), ('config_areas', lambda: tickets.config_areas(root)),
        ('config_citation_skip', lambda: tickets.config_citation_skip(root)), ('config_rewrite_skip', lambda: tickets.config_rewrite_skip(root)),
        ('tickets_cmd', lambda: tickets.tickets_cmd(root)), ('root_guard', lambda: tickets.root_guard(root)),
        ('external_branches', lambda: tickets.external_branches(root)), ('hash_bound_globs', lambda: tickets.hash_bound_globs(root)),
        ('merge_union_globs', lambda: tickets.merge_union_globs(root)), ('merge_union_gate', lambda: tickets.merge_union_gate(root)),
        ('light_scope_globs', lambda: tickets.light_scope_globs(root)), ('pre_verify', lambda: tickets.pre_verify(root)),
        ('merge_gate_declared', lambda: tickets.merge_gate_declared(root)), ('profile', lambda: tickets.profile(root)),
        ('local_gate_commands', lambda: tickets.local_gate_commands(root)), ('config_top_level_allow', lambda: tickets.config_top_level_allow(root)),
        ('config_claim_days', lambda: tickets.config_claim_days(root)), ('new_repo', lambda: tickets.new_repo(root)), ('layout_lines', lambda: tickets.layout_lines(root)),
        ('ticket_dir', lambda: tickets.ticket_dir(root)), ('enabled', lambda: changelog.enabled(str(top))),
        ('config_target', lambda: daily_report.config_target(str(top))), ('verifier_scope_diff', lambda: dispatch.verifier_scope_diff(top / 'src' / 'x')),
        ('inner_loop', lambda: dispatch.inner_loop(top / 'src' / 'x')), ('nested_tickets', lambda: fleet_collect.nested_tickets(str(root))),
        ('reuse_off here', lambda: gate_receipt.reuse_off('x', str(top))), ('reuse_off main', lambda: gate_receipt.reuse_off(str(top / '.git'), str(top / 'none'))),
        ('reuse_off dirs', lambda: gate_receipt.reuse_off('x', 'none', [root])),
        ('config', lambda: sorted(lane_shared.config(top).items())), ('read_thresholds', lambda: report.read_thresholds(top)),
        ('pilot_on', lambda: verify_scope.pilot_on(str(top))), ('_config_root', lambda: wtroot._config_root(top)), ('_config_root none', lambda: wtroot._config_root(None)),
        ('external', external)):
    try:
        said = repr(call())
    except Exception as e:
        said = type(e).__name__ + ': ' + str(e)
    print(name + ' = ' + said)
'''


def case_readers(b):
    b.write({'src/x': 'x\n'})
    b.put()
    b.run(sys.executable, '-c', READ, b.scripts, b.top)


def case_bad_review(b):
    b.put()
    b.run(sys.executable, '-c', 'import sys; sys.path.insert(0, sys.argv[1])\nimport pathlib, tickets\nprint(tickets.pre_verify(pathlib.Path(sys.argv[2])))', b.scripts, b.top / '.sdlc')


def case_work_root_readers(b):
    b.put()
    b.run(sys.executable, '-c', 'import sys; sys.path.insert(0, sys.argv[1])\nimport pathlib, fleet_collect, plan_check, report, tickets\n'
          'root = pathlib.Path(sys.argv[2])\nprint(fleet_collect.work_root(str(root)))\nprint(plan_check.notes_rel(root))\n'
          'print(report.ticket_homes(root))\nprint(tickets.work_dir(root))', b.scripts, b.top / '.sdlc')


ALL = '''ticket_folders: numbered
ticket_store: github
ticket_repo: a/b
areas: ui, api
citation_skip: gen/*
rewrite_skip: cold/*
tickets_cmd: ./t
external_branch: feat/x
hash_bound: gen/**
merge_union: log/**
merge_union_gate: true
light_scope: src/**
pre_verify_role: ui-designer L1
pre_verify_paths: src/**
merge_gate: light
profile: inner-loop
local_gate: make quick
top_level_allow: x*
claim_days: 3
ticket_root: tickets
layout: topics
changelog: fragments
report_target: a/b
verifier_scope: diff
gate_receipts: off
report.retries: 9
tests_gate: pilot
gate_prompts: probes.json other.json
worktree_root: ../elsewhere
write_areas: on
max_writers: 2
area: app src/**
'''
# (case, the settings it runs with)
CASES = (
    (case_write_areas, 'write_areas: on\n'),
    (case_writer_limit, 'write_areas: on\nmax_writers: 1\n'),
    (case_land_gate, 'land_gate: grep good code.txt\n'),
    (case_gate_files, 'land_gate: bash gate.sh\ngate_files: gate.sh\n'),
    (case_plugin_min, 'plugin_min: 999.0\n'),
    (case_work_root, 'work_root: docs/work\n'),
    (case_records_sh, 'work_root: docs/work\n'),
    (case_ticket_store, 'ticket_store: github\nticket_repo: a/b\n'),
    (case_risky_paths, 'risky_paths: src/auth/**\n'),
    (case_worktree_root, 'worktree_root: ../elsewhere\nlanes_root: ../lanes\n'),
    (case_probe, '# none\n'),
    (case_changelog, 'changelog: fragments\n'),
    (case_new, '# mine'),
    (case_numbered, '# mine'),
    (case_migrate_layout, '# mine\nticket_folders: numbered\nlayout: flat\n'),
    (case_migrate_work_root, '# mine\nticket_folders: numbered\nticket_root: tickets\n'),
    (case_migrate_issues, '# mine'),
    (case_onboard, 'work_root: docs/mine\n'),
    (case_fanout, 'merge_gate: light\nticket_folders: numbered\n'),
    (case_copies, 'ticket_folders: numbered\n'),
    (case_commit, 'ticket_root: tickets\nwrite_areas: on\n'),
    (case_readers, ALL),
    (case_bad_review, 'pre_verify_role: ui-designer L1\n'),
    (case_work_root_readers, 'work_root: docs/work\n'),
)


NO_BLOCK = (case_onboard, BLOCK)  # onboard writes in that file itself: onboard.py selftest has the cases (gate_settings)
# (file, the function or the constant that uses roots, the case that is red when it names the file itself). For a file that is no Python: the
# text that asks roots, and the text with a path of its own.
READERS = (
    ('changelog.py', 'enabled', case_changelog),
    ('daily_report.py', 'config_target', case_readers),
    ('dispatch.py', 'verifier_scope_diff', case_readers),
    ('dispatch.py', 'inner_loop', case_readers),
    ('fanout.py', 'preflight', case_fanout),
    ('fanout.py', 'light_refusal', case_fanout),
    ('fanout.py', 'setup', case_copies),
    ('fanout.py', 'land_setup', case_copies),
    ('fanout.py', 'roll_setup', case_copies),
    ('fleet_collect.py', 'settings', case_readers),
    ('fleet_collect.py', 'settings', case_work_root_readers),
    ('gate_receipt.py', 'reuse_off', case_readers),
    ('lane_opening.py', 'probe', case_probe),
    ('lane_shared.py', 'config', case_write_areas),
    ('lane_shared.py', 'config', case_writer_limit),
    ('lane_shared.py', 'config', case_land_gate),
    ('lane_shared.py', 'config', case_gate_files),
    ('loosened.py', 'CONFIG', case_commit),
    ('onboard.py', 'settings_file', case_onboard),
    ('plugin_min.py', 'config_state', case_plugin_min),
    ('plugin_min.py', 'required', case_plugin_min),
    ('plan_check.py', 'notes_rel', case_work_root_readers),
    ('report.py', 'read_thresholds', case_readers),
    ('report.py', 'ticket_homes', case_work_root_readers),
    ('tickets.py', 'config_numbered', case_readers),
    ('tickets.py', '_config_last', case_ticket_store),
    ('tickets.py', 'config_areas', case_readers),
    ('tickets.py', 'config_citation_skip', case_readers),
    ('tickets.py', 'config_rewrite_skip', case_readers),
    ('tickets.py', 'tickets_cmd', case_readers),
    ('tickets.py', 'root_guard', case_readers),
    ('tickets.py', 'ensure_numbered_config', case_numbered),
    ('tickets.py', 'ensure_topics_config', case_migrate_layout),
    ('tickets.py', 'external_branches', case_readers),
    ('tickets.py', 'hash_bound_globs', case_readers),
    ('tickets.py', 'merge_union_globs', case_readers),
    ('tickets.py', 'merge_union_gate', case_readers),
    ('tickets.py', 'light_scope_globs', case_readers),
    ('tickets.py', 'pre_verify', case_bad_review),
    ('tickets.py', 'merge_gate_declared', case_readers),
    ('tickets.py', 'profile', case_readers),
    ('tickets.py', '_gate_commands', case_readers),
    ('tickets.py', 'config_top_level_allow', case_readers),
    ('tickets.py', 'layout_lines', case_readers),
    ('tickets.py', 'work_dir', case_work_root_readers),
    ('tickets.py', 'branch_tickets', case_commit),
    ('tickets.py', 'config_claim_days', case_readers),
    ('tickets.py', 'new_repo', case_readers),
    ('tickets.py', 'new_repo_config', case_new),
    ('tickets.py', 'cmd_new', case_new),
    ('tickets.py', 'cmd_migrate_issues', case_migrate_issues),
    ('tickets.py', 'cmd_migrate_work_root', case_migrate_work_root),
    ('traces/detectors/hygiene.py', 'unregistered_external_branch', case_readers),
    ('verify_scope.py', 'pilot_on', case_readers),
    ('wtroot.py', '_config_root', case_worktree_root),
    ('records.sh', ('python3 "$_records_home/roots.py" state-of "$q"', 'sed -n "s|^work_root:.*|${q%%/docs/*}/.sdlc|p" "${q%%/docs/*}/.sdlc/config"'), case_records_sh),
    ('../hooks/warn-risky-change.sh', ("roots.read_config(os.path.join(top, '.sdlc'))", "open(os.path.join(top, '.sdlc', 'config')).read()"), case_risky_paths),
)
CALL = re.compile(r'\b(?:sdlc_)?roots\.(settings_path|read_config|config_file|write_config|copy_config)\(')
OWN = """

def _own_settings_path(state):
    import pathlib
    return pathlib.Path(state) / 'config'


def _own_read_config(state):
    path = _own_settings_path(state)
    return path.read_text(encoding='utf-8') if path.is_file() else None


_own_config_file = _own_settings_path


def _own_write_config(state, text):
    _own_settings_path(state).write_text(text, encoding='utf-8')


def _own_copy_config(state, other):
    import shutil
    if _own_settings_path(state).is_file():
        shutil.copyfile(_own_settings_path(state), _own_settings_path(other))

"""


def said(base, plugin, place, case, settings, state='set', box=Box):
    """What a case prints and leaves with a plugin, the settings file at place in the state given."""
    with tempfile.TemporaryDirectory(dir=base) as td:
        b = box(pathlib.Path(os.path.realpath(td)) / 'b', plugin, place, settings, state)
        try:
            case(b)
        except (OSError, subprocess.SubprocessError) as e:
            b.note('stopped', f'{type(e).__name__}: {e}{getattr(e, "stderr", "") or ""}')
        for p in (b.top / place,):  # so that the folder can be removed
            if p.is_file():
                p.chmod(0o600)
        return b.text()


def differs(a, b):
    """The first line that is not the same in both texts, or ''."""
    x, y = a.splitlines(), b.splitlines()
    n = next((i for i, (p, q) in enumerate(zip(x, y)) if p != q), min(len(x), len(y)))
    return '' if a == b else f'{(x[n:] or ["(nothing)"])[0][:300]!r} and {(y[n:] or ["(nothing)"])[0][:300]!r}'


def compare(other, cases=None):
    with tempfile.TemporaryDirectory(prefix='settings-check-') as td, concurrent.futures.ThreadPoolExecutor(8) as pool:
        jobs = [(case, settings, state, *(pool.submit(said, td, p, PLACE, case, settings, state) for p in (other, PLUGIN)))
                for case, settings in cases or CASES for state in STATES]
        bad = [f'{case.__name__} {state}: {d}' for case, _, state, x, y in jobs for d in [differs(x.result(), y.result())] if d]
    print('\n'.join(bad + [f'settings_check compare: {len(jobs)} runs, {len(bad)} differ']))
    return 1 if bad else 0


def copy(src, dest, how=os.link):
    """A copy of the scripts and hooks of plugin src in dest, by default with hard links, and symlinks to its other folders."""
    dest.mkdir()
    for p in src.iterdir():
        if p.name in ('scripts', 'hooks'):
            shutil.copytree(p, dest / p.name, copy_function=how)
        else:
            (dest / p.name).symlink_to(p)
    return dest / 'scripts'


def rewrite(path, text):
    if path.suffix == '.py':
        import importlib.util
        pathlib.Path(importlib.util.cache_from_source(str(path))).unlink(missing_ok=True)
    path.unlink()  # a hard link would change the other copies too
    path.write_text(text, encoding='utf-8')


def moved(dest):
    """A copy of this plugin that has its settings at MOVED."""
    scripts = copy(PLUGIN, dest, shutil.copy2)
    text = (scripts / 'roots.py').read_text(encoding='utf-8')
    rewrite(scripts / 'roots.py', text.replace("    return pathlib.Path(state) / 'config'\n", f"    return pathlib.Path(state).parent / '{MOVED}'\n"))
    subprocess.run([sys.executable, '-m', 'compileall', '-q', str(scripts)], check=True, capture_output=True)  # so a copy compiles only what it changed
    return dest


def turned_back(src, dest, name, reader, spans):
    """A copy of plugin src in which one reader (a row of READERS) names the settings file itself. One that does not use roots stays as it is."""
    path = copy(src, dest) / name
    text = path.read_text(encoding='utf-8')
    if isinstance(reader, tuple):
        rewrite(path, text.replace(*reader))
        return dest
    lines = text.splitlines(keepends=True)
    start, end = spans(text)[reader]
    part = CALL.sub(r'_own_\1(', ''.join(lines[start:end]))
    at = next(i for i, x in enumerate(lines) if re.match(r'import roots\b', x)) + 1
    rewrite(path, ''.join(lines[:at]) + OWN + ''.join(lines[at:start]) + part + ''.join(lines[end:]))
    return dest


def python_job(script, *args, cache=None):
    """A fresh process for every command. Only reuse bytecode in this run's
    private cache, keyed by the source contents as well as the script path."""
    if cache is None:
        return [sys.executable, script, *args]
    launch = """
def start():
    import os, sys
    from importlib.machinery import SourceFileLoader
    from importlib.util import source_hash
    prefix, cache = sys.pycache_prefix, sys.argv.pop(1)
    sys.argv.pop(0)
    script = sys.argv[0]
    sys.path[0] = os.path.dirname(script)
    loader = SourceFileLoader('__main__', script)
    sys.pycache_prefix = os.path.join(cache, source_hash(loader.get_data(script)).hex())
    code = loader.get_code('__main__')
    sys.pycache_prefix = prefix
    del globals()['start']
    globals().update(__file__=script, __loader__=loader, __cached__=None)
    exec(code, globals())
start()
"""
    return [sys.executable, '-c', launch, cache, script, *args]


def fresh_script(td):
    """A same-size save in the same second must override even a primed timestamp cache."""
    import py_compile
    script = td / 'reader ü.py'
    script.write_text('print("old")')
    stamp = script.stat().st_mtime_ns
    py_compile.compile(str(script), doraise=True, invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP)
    for word in ('old', 'new'):
        script.write_text(f'print("{word}")')
        os.utime(script, ns=(stamp, stamp))
        got = subprocess.run(python_job(script, cache=td), cwd=td, capture_output=True, text=True, timeout=30)
        if got.returncode or got.stdout.strip() != word:
            return [f'entry point after same-size save: expected {word}, got {got.stdout!r} {got.stderr!r}']
    return []


def follows(td, pool):
    """What is wrong with the readers: a case that does not depend on the settings, one that does not follow them to another file, and a reader
    whose own path no case sees."""
    from functools import cache

    @cache
    def spans(text):
        # Reuse only source locations for identical source text, never a changed script.
        rows = {}
        for node in ast.parse(text).body:
            for key in [getattr(node, 'name', None), *(getattr(t, 'id', None) for t in getattr(node, 'targets', ()))]:
                if key:
                    rows.setdefault(key, (node.lineno - 1, node.end_lineno))
        return rows

    class TestBox(Box):
        def py(self, name, *a, **kw):
            return self.run(*python_job(self.scripts / name, *a, cache=td), **kw)

    away, bad = moved(td / 'moved'), []
    runs = {case: [pool.submit(said, td, plugin, place, case, settings, state, TestBox) for plugin, place, state in (
        (PLUGIN, PLACE, 'set'), (PLUGIN, PLACE, 'missing'), (away, MOVED, 'set'), (PLUGIN, BLOCK, 'set')) if (case, place) != NO_BLOCK] for case, settings in CASES}
    for case, got in runs.items():
        here, none, there, block = (*(x.result() for x in got), got[0].result())[:4]
        bad += [f'{case.__name__}: {why}: {d}' for why, d in (
            ('it says the same with no settings', '' if differs(here, none) else 'nothing differs'), ('with the settings in another file', differs(here, there)),
            ('with the settings in the block', differs(here, block))) if d]

    def back(i):
        name, reader, case = READERS[i]
        label = f'{name} {reader if isinstance(reader, str) else "with its own path"}, {case.__name__}'
        d = differs(runs[case][0].result(), said(td, turned_back(away, td / f'back{i}', name, reader, spans), MOVED, case, dict(CASES)[case], box=TestBox))
        return label, d
    for label, d in pool.map(back, range(len(READERS))):
        if d:
            print(f'settings_check selftest: red with its own path ({label}): {d[:160]}')
        else:
            bad.append(f'{label}: nothing is red when it names the file itself')
    return bad


# ---- a settings block that cannot be used -------------------------------------------------------------------

LINES = 'write_areas: on\nland_gate: none\n'
GOOD = f'# Rules\n\n{START}\n{LINES}{END}\n'
# (the fault, the root AGENTS.md, .sdlc/config, how the refusal of each command starts; '' for no refusal)
RUNNING = plugin_min.running()[0]
FAULTS = (
    ('no fault', GOOD, None, ''),
    ('an old plugin_min beside the block', GOOD, '# the version\nplugin_min: 0.0.1\n', ''),
    ('a new plugin_min beside the block', GOOD, 'plugin_min: 999.0\n', 'plugin_min: <top>/.sdlc/config needs sdlc 999.0 or later'),
    ('no end marker', GOOD.replace(END, ''), None, 'settings: <top>/AGENTS.md:3: the settings block has only this marker'),
    ('no start marker', GOOD.replace(START, ''), None, 'settings: <top>/AGENTS.md:6: the settings block has only this marker'),
    ('two blocks', GOOD + GOOD, None, 'settings: <top>/AGENTS.md:9: a second settings block'),
    ('an unknown key', GOOD.replace('write_areas', 'write_area'), None,
     f'settings: <top>/AGENTS.md:4: `write_area:` is no setting that this plugin version knows (running sdlc {RUNNING}). Correct the spelling or update the plugin'),
    ('a newer setting', GOOD.replace('write_areas', 'future_rule'), 'plugin_min: 999.0\n',
     f'settings: <top>/AGENTS.md:4: this project needs sdlc 999.0 or later (running sdlc {RUNNING}). `future_rule:` is no setting that this plugin version knows. Correct the spelling or update the plugin'),
    ('a value that cannot be read', GOOD.replace('areas: on', 'areas: yes'), None, 'settings: <top>/AGENTS.md:4: cannot read the value of `write_areas: yes`'),
    ('settings in both places', GOOD, 'write_areas: on\n', 'settings: <top>/.sdlc/config:1: `write_areas: on` is a second place for settings'),
)


def refusals(td, fault):
    """What is wrong with the commands that start, check or land work in a repository with this row of FAULTS: each must refuse in one line and
    leave nothing behind, or do its work when there is no fault."""
    what, agents, config, want = fault
    b = Box(td / re.sub(r'\W', '-', what), PLUGIN, PLACE, '', 'set')
    for n in (1, 2):
        b.ticket(n, f'- Files: `src/{n}.py`')
    b.commit('tickets')
    b.write({BLOCK: GOOD})
    b.py('lanes.py', 'open', 'a', '--ticket', 'T-0001', '--kind', 'solo')
    b.write({BLOCK: agents, **({PLACE: config} if config else {})})
    task, run_sh = b.top / '.sdlc' / '0002-t', {**b.env, 'SDLC_DRY_RUN': '1', 'SDLC_CLAUDE_EXEC': '1'}
    bad = []
    for name, cmd in (
            ('lanes.py finish', [sys.executable, b.scripts / 'lanes.py', 'finish', 'T-0001-a']),
            ('dispatch.py prepare', [sys.executable, b.scripts / 'dispatch.py', 'prepare', 'scout', 'L1', task / 'handoff.md']),
            ('solo_run.py run', [sys.executable, b.scripts / 'solo_run.py', 'run', '--task-dir', task, '--tier', 'L1', '--brief', 'x', '--no-worktree']),
            ('run.sh', ['bash', b.scripts / 'run.sh', 'scout', 'L1', task / 'handoff.md']),
            ('lanes.py open', [sys.executable, b.scripts / 'lanes.py', 'open', 'b', '--ticket', 'T-0002', '--kind', 'solo', '--claim'])):
        def state():
            return b.git('log', '--all', '--oneline'), b.git('worktree', 'list'), b.git('status', '--short', '--ignored')
        before = state()
        if cmd[0] == sys.executable:
            cmd = python_job(*cmd[1:], cache=td)
        r = subprocess.run([str(x) for x in cmd], cwd=b.top, env=run_sh if name == 'run.sh' else b.env, capture_output=True, text=True, timeout=300)
        text = (r.stdout + r.stderr).replace(str(b.top), '<top>')
        said = re.sub(r'^(?:lanes\.py|run\.sh): |^claim: T-0002 already claimed\n', '', text)  # open says so before it asks for the version
        if want and name == 'lanes.py finish' and want.startswith('plugin_min'):
            continue  # finish does not start work, and it asks no version
        if want and not (r.returncode and said.startswith(want) and said.count('\n') == 1 and state() == before):
            bad.append(f'{what}: {name}: exit {r.returncode}, wanted one line `{want}` and nothing left behind, got {text[:300]!r}')
        if not want and (r.returncode != (name == 'lanes.py finish') or 'settings: ' in text or 'plugin_min: ' in text):  # finish: no verdict yet
            bad.append(f'{what}: {name}: exit {r.returncode}, {text[:300]!r}')
    return bad


def unusable(td):
    """The readers of case_readers that take a block they cannot use for no settings; the fleet collector may, since it never fails on them."""
    b = Box(td / 'unusable', PLUGIN, PLACE, '', 'set')
    b.write({'src/x': 'x\n', BLOCK: f'{START}\n{ALL}'})
    r = subprocess.run([sys.executable, '-c', READ, str(b.scripts), str(b.top)], cwd=b.top, env=b.env, capture_output=True, text=True)
    lines = r.stdout.splitlines()
    return [f'with a block that cannot be used: {x}' for x in lines if 'AGENTS.md' not in x and x not in ('nested_tickets = False', '_config_root none = None')] + (
        [] if len(lines) > 30 and 'nested_tickets = False' in lines and "reuse_off here = '" in r.stdout and 'read_thresholds = Refuse: ' in r.stdout else [f'the readers with a block that cannot be used: {r.stdout}{r.stderr}'])


# (the committed block, .sdlc/config in the main checkout, what the check says in a worktree with that commit, .sdlc/config there)
VERSIONS = (
    ('future_rule: on\nplugin_min: 998.0\n', 'plugin_min: 999.0\n',
     f'settings: <base>/tree/AGENTS.md:2: this project needs sdlc 999.0 or later (running sdlc {RUNNING}). `future_rule:`'),
    (None, 'plugin_min: 999.0\n', 'plugin_min: <base>/repo/.sdlc/config needs sdlc 999.0 or later'),
    ('claim_days: 3\n', 'plugin_min: 999.0\n', '', 'plugin_min: 0.0.1\n'),
    ('claim_days: 3\n', 'plugin_min: 999.0\n', 'plugin_min: <base>/repo/.sdlc/config needs sdlc 999.0 or later'),
    ('plugin_min: 999.0\n', None, 'plugin_min: <base>/tree/AGENTS.md needs sdlc 999.0 or later'),
    ('plugin_min: 998.0\n', 'plugin_min: 999.0\n', 'plugin_min: <base>/repo/.sdlc/config needs sdlc 999.0 or later'),
    ('plugin_min: 999.0\n', 'plugin_min: 998.0\n', 'plugin_min: <base>/tree/AGENTS.md needs sdlc 999.0 or later'),
    ('plugin_min: 999.0\n', 'plugin_min: 1.x\n', "plugin_min: '1.x' in <base>/repo/.sdlc/config is not a version"),
    ('claim_days: 3\n', 'claim_days: 3\n', ''),
    ('claim_days: 3\n', 'plugin_min: 0.0.1\n', ''),
)


def versions(td, i):
    """What is wrong with the version that counts in row i of VERSIONS."""
    block, config, want, *here = VERSIONS[i]
    b = Box(td / f'version{i}', PLUGIN, PLACE, '', 'set')
    b.write({BLOCK: f'{START}\n{block}{END}\n' if block else '# Rules\n'})
    b.git('add', '-f', BLOCK)
    b.commit('settings')
    b.git('worktree', 'add', '-q', str(b.base / 'tree'))
    b.write({PLACE: config} if config else {})
    b.write({PLACE: x for x in here}, b.base / 'tree')
    r = subprocess.run([sys.executable, str(b.scripts / 'plugin_min.py'), 'check', str(b.base / 'tree')], env=b.env, capture_output=True, text=True)
    text = r.stderr.replace(str(b.base), '<base>')
    return [] if r.returncode == (2 if want else 0) and text.startswith(want) and bool(text) == bool(want) else [
        f'plugin_min in a worktree with {block!r} and {config!r}: exit {r.returncode}, {text!r}']


# (the settings in the block, folders and files, a command of tickets.py, the line that must name the block's file)
MESSAGES = (
    ('work_root: docs/work\n', ('.sdlc/0001-t/handoff.md',), 'check', '0001-t: ticket folder outside the ticket root; AGENTS.md sets work_root'),
    ('ticket_root: tickets\n', ('.sdlc/0001-t/handoff.md',), 'check', '0001-t: ticket folder outside the ticket root; AGENTS.md sets ticket_root: tickets'),
    ('ticket_root: tickets\nlayout: topics\n', ('.sdlc/stray/x',), 'check', 'stray: stray entry at the root; AGENTS.md sets layout: topics'),
    ('work_root: docs/work\n', ('.sdlc/stray.txt',), 'check', 'top_level_allow: line in AGENTS.md)'),
    ('claim_days: 3\n', (), 'mark 5 claimed', 'mark needs an `issue_labels: on` line in AGENTS.md'),
    ('claim_days: 3\n', ('.sdlc/0001-t/handoff.md',), 'check', "every ticket folder has an NNNN- prefix but AGENTS.md lacks 'ticket_folders: numbered'"),
    ('claim_days: 3\n', ('.sdlc/0001-t/handoff.md',), 'check', "(add 'layout: flat' to AGENTS.md to keep it"),
    ('claim_days: 3\n', ('.sdlc/0001-t/handoff.md',), 'archive', 'ticket_folders: numbered in AGENTS.md); nothing written'),
    ('work_root: docs/other\n', (), 'migrate-work-root', 'AGENTS.md already sets work_root: docs/other'),
)


def places(td):
    """What is wrong with the file that a message names when the settings are in the block, and with two readers that need a case of their own."""
    bad = []
    for i, (block, files, command, want) in enumerate(MESSAGES):
        b = Box(td / f'message{i}', PLUGIN, PLACE, '', 'set')
        b.ticket(1)
        text = (b.top / '.sdlc/0001-t/handoff.md').read_text()
        shutil.rmtree(b.top / '.sdlc/0001-t')
        b.write({**{f: text for f in files}, BLOCK: f'{START}\n{block}{END}\n'})
        b.py('tickets.py', '--root', '.sdlc', 'roadmap')  # or check stops at the missing one
        b.py('tickets.py', '--root', '.sdlc', *command.split())
        if want not in b.said[-1]:
            bad.append(f'tickets.py {command} with {block!r} in the block: wanted `{want}`, got {b.said[-1]!r}')
    b = Box(td / 'finish', PLUGIN, BLOCK, 'write_areas: on\n', 'set')
    finish(b, {'code.txt': 'good\n'}, {'code.txt': 'bad\n'})
    if 'add the line `land_gate: <command>` to AGENTS.md, or' not in b.said[-2]:
        bad.append(f'a landing without a land gate: {b.said[-2]!r}')
    # the block at the top is not that of a state folder below, in a commit too
    b = Box(td / 'below', PLUGIN, PLACE, '', 'set')
    b.ticket(1, folder='sub/.sdlc')
    b.write({BLOCK: f'{START}\nticket_root: tickets\n{END}\n'})
    b.git('add', '-f', BLOCK)
    b.commit('all')
    b.run(sys.executable, '-c', 'import sys; sys.path.insert(0, sys.argv[1])\nimport pathlib, tickets\nprint(tickets.branch_tickets(pathlib.Path(sys.argv[2]), "main"))',
          b.scripts, b.top / 'sub' / '.sdlc')
    if "('0001-t', " not in b.said[-1]:
        bad.append(f'a state folder in a subfolder takes the block of the top: {b.said[-1]!r}')
    # a shell script that stops at the first error goes on, and says what is wrong
    b.write({BLOCK: f'{START}\n'})
    b.run('bash', '--posix', '-ec', '. "$1"; records_dir "$2"; echo then', 'bash', b.scripts / 'records.sh', b.top / 'docs' / '0009-x')
    if '/docs/runtime/tasks/0009-x\nthen\n' not in b.said[-1] or 'AGENTS.md:1: the settings block has only this marker' not in b.said[-1]:
        bad.append(f'records.sh with a block that cannot be used: {b.said[-1]!r}')
    return bad


def lacks(known):
    """The keys that a reader takes from the settings and that are not in known (roots.KEYS), so that the block would refuse them."""
    import lane_shared, report
    keys = {*lane_shared.CONFIG_KEYS, *(f'report.{k}' for k in report.THRESHOLDS)}
    for p in [*HERE.rglob('*.py'), *(PLUGIN / 'hooks').glob('*.sh')]:
        if not TEST_FILES.search(p.relative_to(PLUGIN).as_posix()):
            keys.update(re.findall(r"r'\^?\\s\*([a-z]\w+)(?:\\s\*)?:", p.read_text(encoding='utf-8')))
    return sorted(keys - {'none', 'scout', 'hidden_check'} - set(known))  # a line of a plan, of run.sh, and of a benchmark


# ---- the search ---------------------------------------------------------------------------------------------

def names(node):
    """(the names a top-level statement defines, the names it uses)."""
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        made = {node.name}
    else:
        made = {n.id for n in ast.walk(node) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
    return made, {n.id for n in ast.walk(node) if isinstance(n, ast.Name)}


def taken_from(stem, texts):
    """The names that other files take from the file <stem>.py, `*` for all: `from stem import x`, and `stem.x` or `alias.x`."""
    out = set()
    for text in (t for t in texts if stem in t):
        known = '|'.join({stem, *re.findall(rf'\b{stem} as (\w+)', text)})
        out.update(re.findall(rf'\b(?:{known})\.(\w+)', text))
        for names in re.findall(rf'\bfrom [\w.]*\b{stem} import (\([^)]*\)|.*)', text):
            out.update(re.findall(r'\w+|\*', names))
    return out


def tests(tree, taken):
    """The top-level statements that only a selftest uses: a function named so, and what only such code names and no other file takes."""
    parts = [(n, *names(n)) for n in tree.body]
    own = {n for n, made, _ in parts if any(TESTS.search(m) for m in made)}
    more = True
    while more:
        more = {n for n, made, _ in parts if n not in own and made and '*' not in taken and not made & taken
                and (users := [m for m, _, used in parts if m is not n and used & made]) and all(m in own for m in users)}
        own |= more
    return own


def git_words(tree):
    """The `config` of a `git config` command: a word of git(...) or of a list with 'git', and one with an option after it."""
    out = set()
    for n in ast.walk(tree):
        words = n.args if isinstance(n, ast.Call) else n.elts if isinstance(n, (ast.List, ast.Tuple)) else []
        said = [getattr(w, 'value', None) for w in words]
        git = 'git' in said or isinstance(n, ast.Call) and getattr(n.func, 'attr', getattr(n.func, 'id', '')).endswith('git')
        out |= {id(w) for w, x, after in zip(words, said, [*said[1:], '']) if x == 'config' and (git or str(after).startswith('--'))}
    return out


def python_places(rel, files):
    """The line numbers in the Python file rel that build the path, outside its selftest; files is {path: text} of the plugin."""
    if not re.search(r"""config['"]""", files[rel]):
        return  # which saves the time to parse it
    tree, stem = ast.parse(files[rel]), pathlib.Path(rel).stem
    skip = git_words(tree)
    skip |= {id(x) for n in tree.body if rel == 'scripts/roots.py' and getattr(n, 'name', '') == 'config_file' for x in ast.walk(n)}
    found = [(part, n.lineno) for part in tree.body for n in ast.walk(part)
             if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in skip and re.fullmatch(r'(?:\S*[/:])?config', n.value)]
    if found:
        own = tests(tree, taken_from(stem, [t for r, t in files.items() if r != rel]))
        yield from (line for part, line in found if part not in own)


def shell_places(text):
    """The line numbers in a shell script, and in the Python inside it, that build the path, outside its selftest."""
    inside = False
    for n, line in enumerate(text.splitlines(), 1):
        m = re.match(r'(\w+) *\(\)', line)
        inside = bool(TESTS.search(m.group(1))) if m else inside
        code = re.sub(r'(?:^|\s)#.*', '', line)
        if not inside and re.search(r"""(['"])config\1|/config(?![\w./-])""", code):
            yield n
        if line.startswith('}') or m and line.rstrip().endswith('}'):  # the function ends here
            inside = False


def scanned(rel):
    """Whether paths() reads this plugin-relative path, including the scripts and hooks run by CASES."""
    return rel.endswith(SUFFIXES) and not TEST_FILES.search(rel)


def paths(plugin):
    """The places outside roots.config_file that build the path of the settings file, and the rows of NOT_A_READ that no line needs."""
    plugin, files = pathlib.Path(plugin), {}
    for p in sorted(p for suffix in SUFFIXES for p in plugin.rglob('*' + suffix)):
        rel = p.relative_to(plugin).as_posix()
        if scanned(rel):
            files[rel] = p.read_text(encoding='utf-8')
    bad, used = [], set()
    for rel, text in files.items():
        lines = text.splitlines()
        found = python_places(rel, files) if rel.endswith('.py') else shell_places(text)
        for n in sorted(set(found)):
            row = next((r for r in NOT_A_READ if r[0] == rel and r[1] in lines[n - 1]), None)
            used.add(row)
            if not row:
                bad.append(f'{rel}:{n}: it builds the path of the settings file; use roots.read_config(state), or roots.settings_path(state) for '
                           f'a message, in shell `roots.py state-of <path>`: {lines[n - 1].strip()[:120]}')
    return bad + [f'settings_check.py: no line needs the NOT_A_READ row {r[0]}, {r[1]!r}' for r in NOT_A_READ if r not in used]


IN = "def f(top):\n    return "  # a function that nothing in its file calls, as a script's own ones for another script are
HOOK = "#!/bin/bash\npython3 - <<'PY'\nimport os\n"
# (what, file, text, the lines the search reports, the text of another script beside it)
PLACES = (
    ('a script joins the names', 'scripts/a.py', IN + "os.path.join(top, '.sdlc', 'config')\n", [2]),
    ('a script joins with /', 'scripts/a.py', IN + "top / 'config'\n", [2]),
    ('a script has the path in one string', 'scripts/a.py', "PATH = '.sdlc/config'\n", [1]),
    ('a script has it in an f-string', 'scripts/a.py', IN + "f'{top}/config'\n", [2]),
    ('a script names it in a branch', 'scripts/a.py', IN + "f'{top}:config'\n", [2]),
    ('a script of a skill', 'skills/x/scripts/a.py', IN + "top / 'config'\n", [2]),
    ('a hook, in its Python', 'hooks/a.sh', HOOK + "print(open(os.path.join(top, '.sdlc', 'config')).read())\nPY\n", [4]),
    ('a hook, in its Python, with the other quotes', 'hooks/a.sh', HOOK + 'print(os.path.join(top, "config"))\nPY\n', [4]),
    ('a shell script', 'scripts/a.sh', 'top=$1\ngrep x "$top/.sdlc/config"\n', [2]),
    ('a shell script without quotes', 'scripts/a.sh', 'cfg=$1/.sdlc/config\n', [1]),
    ('a shell script after its selftest', 'scripts/a.sh', 'run_selftest() {\n  : >"$t/.sdlc/config"\n}\ncat .sdlc/config\n', [4]),
    ('a shell script after a selftest function on one line', 'scripts/a.sh', 'run_selftest() { : >"$t/.sdlc/config"; }\ncat .sdlc/config\n', [2]),
    ('a comment in a shell script', 'scripts/a.sh', '# reads .sdlc/config\ntrue  # not .sdlc/config\n', []),
    ('another file in a shell script', 'scripts/a.sh', 'cat ~/.codex/config.toml x/config-old x/config/y\n', []),
    ('a text about the settings', 'scripts/a.py', IN + "'add the line to .sdlc/config'\n", []),
    ('an option of a tool', 'scripts/a.py', IN + "['ruff', '--config', top]\n", []),
    ('git config through a helper', 'scripts/a.py', IN + "_git(top, 'config', 'user.name', 'x')\n", []),
    ('git config in a list', 'scripts/a.py', IN + "['git', 'config', 'user.name']\n", []),
    ('git config with an option', 'scripts/a.py', IN + "out(top, 'config', '--get', 'user.name')\n", []),
    ('a selftest', 'scripts/a.py', "def selftest():\n    write('.sdlc/config')\n", []),
    ('a case', 'scripts/a.py', "def case_x():\n    write('.sdlc/config')\n", []),
    ('a helper and a table that only the selftest names', 'scripts/a.py',
     "FILES = {'.sdlc/config': ''}\ndef put():\n    write(FILES, 'config')\ndef selftest():\n    put()\n", []),
    ('a function that the selftest and another one call', 'scripts/a.py', IN + "top / 'config'\ndef selftest():\n    f(1)\ndef main():\n    f(2)\n", [2]),
    ('one that the selftest and another script call', 'scripts/a.py', IN + "top / 'config'\ndef selftest():\n    f(1)\n", [2], 'import a\na.f(1)\n'),
    ('one that another script calls by another name', 'scripts/a.py', IN + "top / 'config'\ndef selftest():\n    f(1)\n", [2], 'import a as b\nb.f(1)\n'),
    ('one that another script imports', 'scripts/a.py', IN + "top / 'config'\ndef selftest():\n    f(1)\n", [2], 'from a import f\n'),
    ('one of a script that another imports whole', 'scripts/a.py', IN + "top / 'config'\ndef selftest():\n    f(1)\n", [2], 'from a import *\n'),
    ('the function in roots.py', 'scripts/roots.py', "def config_file(state):\n    return state / 'config'\n", []),
    ('another function in roots.py', 'scripts/roots.py', IN + "top / 'config'\n", [2]),
    ('config_file in another script', 'scripts/a.py', "def config_file(state):\n    return state / 'config'\n", [2]),
    ('a test file', 'scripts/a-selftest.py', "PATH = '.sdlc/config'\n", []),
    ('a shell test file', 'scripts/a-selftest.sh', 'cat .sdlc/config\n', []),
    ('a file of the tests of lanes.py', 'scripts/lanes_tests/a.py', "PATH = '.sdlc/config'\n", []),
    ('a selftest.py in a folder', 'scripts/traces/selftest.py', "PATH = '.sdlc/config'\n", []),
    ('a test of a skill', 'skills/x/scripts/test_a.py', "PATH = '.sdlc/config'\n", []),
    ('a fixture', 'scripts/fixtures/a.py', "PATH = '.sdlc/config'\n", []),
    ('a library from outside', 'scripts/_vendor/a.py', "PATH = '.sdlc/config'\n", []),
    ('a recorded benchmark', 'bench/results/a.py', "PATH = '.sdlc/config'\n", []),
    ('a line of NOT_A_READ', 'scripts/verify_scope.py', "RECORD_NAMES = ('config', 'base-sha')\n", []),
    ('the text of that line in another file', 'scripts/a.py', "RECORD_NAMES = ('config', 'base-sha')\n", [1]),
    ('another line in that file', 'scripts/verify_scope.py', "NAMES = ('config', 'base-sha')\n", [1]),
)


def searches(td):
    """The rows of PLACES the search gets wrong, and what it does with rows of NOT_A_READ that no line needs."""
    bad = []
    for i, (what, rel, text, want, *other) in enumerate(PLACES):
        plugin = td / f'place{i}'
        for name, x in ((rel, text), ('scripts/other.py', ''.join(other))):
            (plugin / name).parent.mkdir(parents=True, exist_ok=True)
            (plugin / name).write_text(x)
        said = paths(plugin)
        got = [int(x.split(':')[1]) for x in said if x.startswith(f'{rel}:')]
        if got != want:
            bad.append(f'{what}: lines {got}, wanted {want}')
    if not any('NOT_A_READ row' in x and 'STATE_KEEP' in x for x in said):
        bad.append('a row of NOT_A_READ that no line needs is not reported')
    with contextlib.redirect_stdout(io.StringIO()) as out:
        if main(['paths', str(plugin)]) != 1 or main(['paths']) != 0:
            bad.append(f'paths: the exit code is wrong: {out.getvalue()}')
    return bad


# ---- the state folder (T-1338) ------------------------------------------------------------------------------

BY_HAND = {'T-NNNN': 'T-0007', 'NNNN': '0007', '<slug>': 'hand', '<title>': 'Hand', '<by>': 'ada', '<one line>': 'by hand', 'YYYY-MM-DD': '2026-12-26'}
IN_BLOCK = 'the settings block of AGENTS.md'


def summary_tie(root):
    """Force the same tick and try both directory orders, even on a fine-grained file system."""
    import board
    from unittest.mock import patch
    tasks = board.task_dirs(root)
    for task in tasks:
        os.utime(task / 'handoff.md', (1700000000, 1700000000))
    bad = []
    for dirs in (tasks, tasks[::-1]):
        with patch.object(board, 'task_dirs', return_value=dirs):
            got = board.summary(root)
        if got != 'two not planned':
            bad.append(f'folder: board.summary with equal times, {[d.name for d in dirs]}: {got}')
    return bad


def folder(td):
    """What is wrong with the state folder of a new project, whose settings are in the block: nothing of it is in git, only a command that
    writes there makes it, with a .gitignore, the ledger and by-hand.md are in the ticket folder, and messages name the block."""
    import argparse, json, types
    import board, changelog, check_select, codex_exec, codex_exchange, daily_report, dispatch, fanout, fleet_status, issue_sweep, lane_closing, lane_opening
    import lane_shared, messages, order, report, session_record, solo_run, steps, supervisor, task_paths, tickets
    bad = []
    env = dict({k: v for k, v in os.environ.items() if not k.startswith(('GIT_', 'SDLC_', 'CODEX'))}, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1',
               HOME=str(td / 'home'), **{f'GIT_{who}_{x}': 'a@b' for who in ('AUTHOR', 'COMMITTER') for x in ('NAME', 'EMAIL')})

    def need(ok, what):
        if not ok:
            bad.append(f'folder: {what}')

    def run(top, *cmd):
        return subprocess.run([str(x) for x in cmd], cwd=top, env=env, capture_output=True, text=True, timeout=300)

    def py(top, name, *a):
        r = run(top, *python_job(HERE / name, *a, cache=td))
        return r.returncode, r.stdout + r.stderr

    def git(top, *a):
        return run(top, 'git', *a).stdout

    def commit(top):
        git(top, 'add', '-A')
        git(top, 'commit', '-q', '-m', 'x')

    def clone(name, src=None):
        run(td, 'git', 'clone', '-q', src or first, td / name)
        return td / name

    def reads(top, when):
        for cmd in (('tickets.py', 'list'), ('tickets.py', 'check'), ('lanes.py', 'list'), ('onboard.py', 'check'), ('docs_check.py',)):
            rc, said = py(top, *cmd)
            need(rc == 0 and not (top / '.sdlc').exists(), f'{" ".join(cmd)} {when}: {rc}, or it makes the folder: {said[-400:]}')

    # a new project: a new, a claimed and a closed ticket
    first = td / 'first'
    first.mkdir()
    git(first, 'init', '-q', '-b', 'main')
    rc, said = py(first, 'onboard.py', 'setup', '--init', '--yes')
    need(rc == 0 and not (first / '.sdlc').exists(), f'setup --init: {rc} {said[-400:]}')
    commit(first)
    reads(first, 'in a new project')
    for cmd in (('roadmap',), ('new', 'feature', 'one', 'One'), ('new', 'feature', 'two', 'Two'), ('claim', 'T-0001', '--by', 'ada'), ('claim', 'T-0002', '--by', 'ada')):
        rc, said = py(first, 'tickets.py', *cmd)
        need(rc == 0 and not (first / '.sdlc').exists(), f'tickets.py {" ".join(cmd)}: {rc}, or it makes the folder: {said[-400:]}')
    commit(first)
    rc, said = py(first, 'tickets.py', 'close', 'one', '--reason', 'done elsewhere')
    need(rc == 0 and (first / '.sdlc/runtime/close.lock').is_file(), f'close: {rc} {said[-400:]}')
    need((first / '.sdlc/.gitignore').read_text() == '*\n' and not (first / '.gitignore').exists(), 'close: the folder is made without its .gitignore')
    need('.sdlc' not in git(first, 'status', '--porcelain', '-uall'), f'git status shows the folder: {git(first, "status", "--porcelain", "-uall")}')
    need('router:' not in (first / 'docs/tickets/two/handoff.md').read_text(), 'a new ticket has a router: line')
    old = (first / 'docs/tickets/one/handoff.md')  # as a ticket closed before T-1338 has it
    old.write_text(old.read_text().replace('\ncreated: ', '\nrouter: .sdlc/CONTEXT.md  # how to claim and close this ticket\ncreated: ', 1))
    commit(first)
    need(git(first, 'ls-files', '.sdlc') == '', f'git has {git(first, "ls-files", ".sdlc")}')
    reads(clone('fresh'), 'in a fresh clone')
    need('status: done' in old.read_text() and '\nrouter: .sdlc/CONTEXT.md' in old.read_text(), 'the closed ticket has no router: line, so the clone tests nothing')

    rc, said = py(td / 'fresh', 'onboard.py', 'migrate-context', '--apply')
    need(rc == 0 and not (td / 'fresh/.sdlc').exists(), f'onboard.py migrate-context: {rc}, or it makes the folder: {said[-400:]}')

    entry = (first / 'docs/tickets/CONTEXT.md').read_text()
    need('`sdlc:ticket` skill' in entry and '](by-hand.md)' in entry and '<' not in entry.replace('<!--', ''), f'docs/tickets/CONTEXT.md: {entry}')
    top = clone('launcher')
    agents = top / 'AGENTS.md'
    agents.write_text(agents.read_text().replace('work_root: docs/tickets\n', 'work_root: docs/tickets\ntickets_cmd: ./t\n'))
    py(top, 'tickets.py', 'roadmap')
    need('`./t` runs `tickets.py`' in (top / 'docs/tickets/CONTEXT.md').read_text(), f'tickets_cmd: {(top / "docs/tickets/CONTEXT.md").read_text()}')
    for mode in ('factory', 'hybrid', 'live'):  # what the managed block names in each mode
        top = td / f'mode-{mode}'
        top.mkdir()
        git(top, 'init', '-q', '-b', 'main')
        rc, said = py(top, 'onboard.py', 'setup', '--init', '--yes', '--mode', mode)
        text = (top / 'AGENTS.md').read_text()
        need(rc == 0 and '`sdlc:ticket` skill' in text and not re.search(r"\.sdlc|plugin's `|scripts/|INSTRUCTIONS|CLAUDE_PLUGIN", text), f'the managed block in mode {mode}: {rc} {text}')
        if mode == 'live':  # T-1401: the light setup, before and with its first ticket
            commit(top)
            reads(top, 'in a light setup')
            need(not (top / 'docs').exists(), 'a light setup has a docs folder')
            run(top, sys.executable, HERE / 'roots.py', 'make', top / '.sdlc/x')
            need((top / '.sdlc/.gitignore').is_file() and git(top, 'status', '--porcelain', '-uall') == '', 'the state folder of a light setup is in git')
            shutil.rmtree(top / '.sdlc')
            rc, said = py(top, 'tickets.py', 'new', 'feature', 'one', 'One')
            need(rc == 0, f'the first ticket of a light setup: {rc} {said[-400:]}')
            commit(top)
            reads(top, 'with the first ticket of a light setup')

    # by hand in a clone, with git and a shell alone: the four blocks of the page as they stand
    for numbered in (False, True):
        top = clone(f'hand{numbered}')
        if numbered:
            agents = top / 'AGENTS.md'
            agents.write_text(agents.read_text().replace('work_root: docs/tickets\n', 'work_root: docs/tickets\nticket_folders: numbered\n'))
            py(top, 'tickets.py', 'roadmap')
        page = (top / 'docs/tickets/by-hand.md').read_text()
        name = '0007-hand' if numbered else 'hand'
        for block, there, want in (('New', name, 'status: proposed'), ('Claim', name, 'claimed_by: ada 2026-12-26'), ('Release', name, 'status: ready'),
                                   ('Claim', name, 'status: claimed'), ('Close', ('.' if numbered else '') + name, 'closed by hand (unverified)')):
            script = re.search(rf'^## {block}\n.*?^```sh\n(.*?)^```', page, re.S | re.M).group(1)
            for a, b in BY_HAND.items():
                script = script.replace(a, b)
            r = subprocess.run(['sh', '-e', '-c', script], cwd=top, env=dict(env, PATH='/usr/bin:/bin'), capture_output=True, text=True)
            text = (top / 'docs/tickets' / there / 'handoff.md')
            text = text.read_text() if text.is_file() else ''
            need(r.returncode == 0 and want in text and 'router' not in text + page, f'by-hand.md, {block} (numbered {numbered}): {r.returncode} {r.stderr} {text!r}')
        need(not (top / '.sdlc').exists() and py(top, 'tickets.py', 'roadmap')[0] == 0 and py(top, 'tickets.py', 'check')[0] == 0, f'check after by-hand.md (numbered {numbered})')

    # each script that writes there can be the first
    row, results = {'attempt_id': 'a', 'role': 'solo'}, td / 'source'
    results.mkdir()
    (results / 'runs.jsonl').write_text(json.dumps(row) + '\n')
    (results / 'note.md').write_text('x\n')
    (results / 'jobs.json').write_text('{"jobs": []}')

    def session(top):
        said = td / 'transcript.jsonl'
        said.write_text(json.dumps({'type': 'assistant', 'timestamp': '2026-12-26T10:00:00Z', 'message': {'model': 'x', 'usage': {}}}) + '\n')
        session_record.record({'cwd': str(top), 'transcript_path': str(said)}, {})

    def record(top):
        os.environ['SDLC_CHECK_RECORD'] = str(top / check_select.RECORD)
        try:
            check_select.write_record(str(results / 'jobs.json'), 'fast', 'a', 'b')
        finally:
            del os.environ['SDLC_CHECK_RECORD']

    def exchange(top):
        was, there = codex_exchange.wait_for_agent, os.getcwd()
        try:
            codex_exchange.wait_for_agent = lambda *a: 0
            os.environ['SDLC_CODEX_TRANSPORT'] = 'subagent'
            os.chdir(top)
            codex_exec.run('solo', 'L1', 'x')
        finally:
            os.environ.pop('SDLC_CODEX_TRANSPORT', None)
            os.chdir(there)
            codex_exchange.wait_for_agent = was

    now = report.utcnow()
    for what, write in (
            ('order.records_dir', lambda top: order.records_dir(top / 'docs/tickets/two', create=True)),
            ('records.sh', lambda top: run(top, 'bash', '-c', f'. "{HERE}/records.sh"; records_dir_make "$PWD/docs/tickets/two"')),
            ('roots.py make', lambda top: py(top, 'roots.py', 'make', top / '.sdlc/x')),
            ('messages.py register', lambda top: py(top, 'messages.py', 'register', '--name', 'a', '--harness', 'claude')),
            ('messages.write_entries', lambda top: messages.write_entries(str(top / '.sdlc/messages'))),
            ('supervisor.py init', lambda top: py(top, 'supervisor.py', 'init')),
            ('check_select.write_record', record),
            ('report._write_snapshot', lambda top: report._write_snapshot(top, {}, now)),
            ('report.py', lambda top: py(top, 'report.py', 'render', 'summary')),
            ('daily_report.write_state', lambda top: daily_report.write_state(str(top), now)),
            ('issue_sweep.write_state', lambda top: issue_sweep.write_state(top / issue_sweep.DEFAULT_STATE, {})),
            ('session_record.record', session),
            ('dispatch.prune_edit', lambda top: dispatch.prune_edit(top, lambda entries: entries)),
            ('codex_exec.run', exchange),
            ('tickets.record_issue_base', lambda top: tickets.record_issue_base(top / '.sdlc', 'T-0002', 'x')),
            ('tickets.close_lock', lambda top: tickets.close_lock(top / '.sdlc').close()),
            ('lane_closing.merge_runs', lambda top: lane_closing.merge_runs(results / 'runs.jsonl', top / '.sdlc/runtime/tasks/two/runs.jsonl')),
            ('lane_closing.copy_newer', lambda top: lane_closing.copy_newer(results / 'only', top / '.sdlc/runtime/tasks/two'))):
        (results / 'only').mkdir(exist_ok=True)
        (results / 'only/note.md').write_text('x\n')
        top = clone('write-' + re.sub(r'\W+', '-', what))
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                write(top)
        except Exception as e:
            need(False, f'{what}: {type(e).__name__}: {e}')
        made = sorted(p.relative_to(top).as_posix() for p in (top / '.sdlc').rglob('*') if p.is_file())
        need('.sdlc/.gitignore' in made and (len(made) > 1 or what == 'roots.py make') and git(top, 'status', '--porcelain', '-uall') == '', f'{what}: {made}, git status {git(top, "status", "--porcelain", "-uall")!r}')
        if what.startswith('messages'):
            need(py(top, 'docs_check.py')[0] == 0, f'{what}: docs_check.py asks for a route to the mailbox: {py(top, "docs_check.py")[1][-400:]}')
            need('.sdlc/messages/CONTEXT.md' in made, f'{what}: the mailbox has no guidance: {made}')

    # a checkout with settings and tickets and no folder counts as one that uses SDLC
    main, wt = clone('main'), td / 'lane'
    # A clone can give both tickets the same timestamp. The summary shows
    # the ticket with the newest file, which must be the open one here.
    for name, stamp in (('one', 1000000000), ('two', 1000000010)):
        os.utime(main / 'docs/tickets' / name / 'handoff.md', (stamp, stamp))
    git(main, 'worktree', 'add', '-q', '-b', 'integration', str(wt))
    text = wt / 'docs/tickets/two/handoff.md'
    text.write_text(text.read_text().replace('\ncreated: ', '\nbranch: feat\nworktree: x\ncreated: ', 1))
    commit(wt)
    ctx = types.SimpleNamespace(top=str(main), cwd=str(main))
    real = lane_opening.wtroot.owner_tree
    lane_opening.wtroot.owner_tree = lambda *a, **k: wt
    try:
        tree = lane_opening.record_tree(ctx, str(wt), '.sdlc', ['T-0002'])
    finally:
        lane_opening.wtroot.owner_tree = real
    need(tree == (wt, None), f'lane_opening.record_tree: {tree}')
    need(tickets.worktree_pairs(main / '.sdlc') != [], 'tickets.worktree_pairs: no pair')
    need('id: T-0002' in (tickets.handoff_text(main / '.sdlc', 'T-0002') or ''), 'tickets.handoff_text: none')
    need(lane_closing.close_tree(ctx, None, 'integration') == wt, 'lane_closing.close_tree: the main checkout')
    gone = {'tickets': ['T-0099'], 'path': str(wt), 'exists': False, 'branch': 'feat', 'lane': 'feat'}
    need('not found' in (lane_closing.unfinished(ctx, gone, 'integration') or ''), 'lane_closing.unfinished: a ticket that is nowhere')
    cleared = lane_closing.clear_integration_record(ctx, dict(gone, tickets=['T-0002']), 'integration', wt)[1]
    need(cleared == ['T-0002'], f'lane_closing.clear_integration_record: {cleared}')
    bad += summary_tie(main / '.sdlc')
    for what, call in (('task_paths.sweep', lambda: task_paths.sweep(main / '.sdlc')[0]), ('board.summary', lambda: board.summary(main / '.sdlc'))):
        try:
            got = call()
        except Exception as e:
            got = [f'{type(e).__name__}: {e}']
        need('two' in str(got), f'{what}: {got}')
    need('two' in py(main, 'board.py', '--root', '.sdlc')[1], f'board.py: {py(main, "board.py", "--root", ".sdlc")}')
    got = fleet_status.scan_repo({'name': 'main', 'path': str(main)}, [], now, 60, False)['tickets']
    need('T-0002' in got, f'fleet_status.scan_repo: {got}')
    need(lane_opening.claim(main / '.sdlc', 'T-0002')[0] == 'local', f'lane_opening.claim: {lane_opening.claim(main / ".sdlc", "T-0002")}')
    need(lane_opening.claim_holder(main / '.sdlc', ['T-0002']) == 'ada', f'lane_opening.claim_holder: {lane_opening.claim_holder(main / ".sdlc", ["T-0002"])!r}')
    text.write_text(text.read_text().replace('\ncreated: ', '\nbranch: feat\ncreated: ', 1))
    need(lane_opening.ticket_branch(wt / '.sdlc', ['T-0002']) == 'feat', 'lane_opening.ticket_branch: none')
    git(wt, 'checkout', '-q', '--', '.')
    got = fanout.owner_root({'cwd': main, 'top': main, 'root': main / '.sdlc', 'integ_dir': wt}, 'config')
    need(got == wt / '.sdlc', f'fanout.owner_root: {got}')
    held = main / 'docs/tickets/two/handoff.md'
    text = held.read_text()
    held.write_text(re.sub(r'\nclaimed_by: .*', '', text))
    got = lane_opening.open_lane('c', tickets=['T-0002'], kind='solo', dry_run=True, cwd=str(main), check_claim=False)
    held.write_text(text)
    need(str(got.get('message', got)).startswith('would open'), f'lane_opening.open_lane for fanout.py: {got}')
    for cmd in (('run', 'x=T-0002', '--dry-run'), ('land', 'integration')):
        said = py(main, 'fanout.py', *cmd)[1]
        need('is not a dir' not in said and said, f'fanout.py {" ".join(cmd)}: {said[-300:]}')
    need(not (main / '.sdlc').exists() and not (wt / '.sdlc').exists(), 'a script that only looks made the folder')
    for name, remote, into in (('open-pr', True, ()), ('open-local', False, ()), ('open-into', False, ('--into', 'integration'))):
        top = clone(name)
        if not remote:
            git(top, 'remote', 'remove', 'origin')
        if into:
            git(top, 'worktree', 'add', '-q', '-b', 'integration', str(td / f'{name}-tree'))
        (top / 'docs/tickets/two/skips.md').write_text('lane: solo\n')
        rc, said = py(top, 'lanes.py', 'open', 'b', '--ticket', 'T-0002', '--kind', 'solo', *into)
        there = (td / f'{name}-tree' if into else top) / 'docs/tickets/two/handoff.md'
        need(rc == 0 and ('not recorded: main tracks origin/main' in said) == remote and ('\nbranch: ' in there.read_text()) != remote, f'lanes.py open, {name}: {rc} {said}')
        leaf = re.search(r'^opened (\S+) at ', said, re.M)
        rc, closed = py(top, 'lanes.py', 'close', leaf.group(1) if leaf else 'none')
        need(rc == 0 and '\nbranch: ' not in there.read_text(), f'lanes.py close, {name}: {rc} {closed[-400:]}')
        need('moved' in said and not (top / 'docs/tickets/two/skips.md').exists() and not (top / '.sdlc').exists(), f'lanes.py open, {name}, skips.md: {said}')

    # the ledger: in the ticket folder, and read in the old place as long as there is none
    top = clone('ledger')
    lanes = td / 'ledger-lanes'
    git(top, 'worktree', 'add', '-q', '-b', 'fanout/x', str(lanes / 'integration'))
    integ = lanes / 'integration'
    settle = argparse.Namespace(root='.sdlc', integration='fanout/x')

    def covered():
        was = os.getcwd()
        try:
            os.chdir(top)
            fanout.require_covered(top, settle)
        except fanout.Refuse as e:
            return str(e)
        finally:
            os.chdir(was)

    def merge(n):
        (integ / f'{n}.txt').write_text('x\n')
        git(integ, 'add', '-A')
        git(integ, 'commit', '-q', '-m', f'Merge feat: T-000{n}')

    def light():
        return [t for _, t in board.uncovered_merges(integ, pathlib.Path('.sdlc'), lambda *a: git(integ, *a))]

    merge(1)
    tip = git(integ, 'rev-parse', 'HEAD').strip()
    need('is uncovered: no ' in (covered() or ''), f'settle with no ledger: {covered()}')
    (integ / '.sdlc').mkdir()
    (integ / '.sdlc/gate-ledger.jsonl').write_text(json.dumps({'from': tip, 'to': tip, 'rc': 0}) + '\n')
    git(integ, 'add', '-f', '.sdlc/gate-ledger.jsonl')
    git(integ, 'commit', '-q', '-m', 'cover')
    need(covered() is None, f'settle with the ledger in the old place: {covered()}')
    merge(2)
    try:
        need(light() == ['T-0002'], f'board with the ledger in the old place: {light()}')
    except Exception as e:
        need(False, f'board.uncovered_merges: {type(e).__name__}: {e}')
    rc, said = py(top, 'fanout.py', 'cover', 'fanout/x', '--gate', 'echo ok', '--no-gate-lock')
    ledger = integ / 'docs/tickets/gate-ledger.jsonl'
    last = json.loads(ledger.read_text().splitlines()[-1]) if ledger.is_file() else {}
    need(rc == 0 and last.get('from') == tip and last.get('rc') == 0 and [m['ticket'] for m in last['merges']] == ['T-0002'], f'cover: {rc} {last} {said[-400:]}')
    need('docs/tickets/gate-ledger.jsonl' in git(integ, 'ls-files') and covered() is None and light() == [], f'settle and board after cover: {covered()} {light()}')
    merge(3)
    need('older than the tip' in (covered() or '') and light() == ['T-0003'], f'settle and board after a merge that no cover saw: {covered()} {light()}')
    rc, said = py(top, 'fanout.py', 'cover', 'fanout/x', '--gate', 'echo ok', '--no-gate-lock')
    rows = [json.loads(x) for x in ledger.read_text().splitlines()]
    need(rc == 0 and len(rows) == 2 and rows[1]['from'] == rows[0]['to'], f'a second cover: {rc} {rows} {said[-400:]}')
    # what settle and sync do in the integration tree finds the state root there, not the folder of the ledger
    (integ / '.sdlc/runtime/tasks/two').mkdir(parents=True)
    (integ / '.sdlc/runtime/tasks/two/solo-L1.running').write_text('')
    was, green = os.getcwd(), fanout.gate_receipt.still_green
    args, seen = argparse.Namespace(root='.sdlc', integration='fanout/x', gate=['true'], records=['docs/tickets'], notes_of='T-0002', lanes_dir=None), []
    merge(4)  # no cover has seen the tip
    try:
        os.chdir(top)
        fanout.gate_receipt.still_green = lambda wt, gate, records, head, homes, notes: seen.append((homes, notes)) or (['0' * 40], [{'receipt': 'r', 'log': 'l'}])
        need([x.split(': ')[-1] for x in fanout.running_roles(args, top)] == ['solo-L1 (two)'], f'fanout.running_roles: {fanout.running_roles(args, top)}')
        with contextlib.redirect_stdout(io.StringIO()):
            fanout.settle_forward(args, top, 'main')
    finally:
        fanout.gate_receipt.still_green = green
        os.chdir(was)
    need(seen == [((integ / '.sdlc',), ('docs/tickets/NOTES.md', 'T-0002'))], f'fanout.settle_forward: {seen}')
    (integ / '.sdlc/runtime/tasks/two/solo-L1.running').unlink()
    lane = lanes / 'lane'
    git(top, 'worktree', 'add', '-q', '-b', 'feat', str(lane))
    for tree, slug in ((top, 'three'), (integ, 'four'), (lane, 'five')):  # each changes the same lines of the roadmap
        py(tree, 'tickets.py', 'new', 'feature', slug, slug)
        commit(tree)
    for what, cmd, tree, want in (('settle --catch-up', ('settle', 'fanout/x', '--catch-up'), integ, ('three', 'four')),
                                  ('sync', ('sync', 'feat', '--integration', 'fanout/x'), lane, ('three', 'four', 'five'))):
        rc, said = py(top, 'fanout.py', *cmd)
        text = (tree / 'docs/tickets/ROADMAP.md').read_text()
        need(rc == 0 and all(x in text for x in want), f'fanout.py {what}: {rc} {said[-400:]}')
    rc, said = py(top, 'fanout.py', 'cover', 'fanout/x', '--gate', 'echo ok', '--no-gate-lock')
    rc, said = py(top, 'fanout.py', 'settle', 'fanout/x', '--require-covered')
    need(rc == 0 and (top / '3.txt').is_file(), f'settle --require-covered: {rc} {said[-400:]}')
    rc, said = py(top, 'docs_check.py')
    need(rc == 0 and 'by-hand' not in said, f'docs_check.py with the ledger and by-hand.md: {rc} {said[-400:]}')
    agents = (top / 'AGENTS.md').read_text()
    (top / 'AGENTS.md').write_text(agents.replace(END, ''))
    rc, said = py(top, 'fanout.py', 'cover', 'fanout/x', '--gate', 'echo ok', '--no-gate-lock')
    need(rc == 2 and 'Traceback' not in said and 'AGENTS.md' in said, f'cover with a block that cannot be used: {rc} {said[-400:]}')
    (top / 'AGENTS.md').write_text(agents)
    ledger = top / 'docs/tickets/gate-ledger.jsonl'
    ledger.write_text(ledger.read_text() + '{"log": "/Users/x/y"}\n')
    commit(top)
    need(re.search(r'docs/tickets/gate-ledger\.jsonl:\d+: absolute path', py(top, 'tickets.py', 'check')[1]), 'tickets.py check does not look for a path in the ledger')

    # a message that tells where a setting goes names the block here, and the old file in an old project; a value that cannot be is refused
    # by roots.py when it is in the block, with its line (FAULTS)
    for what, settings, call, want in (
            ('changelog.need_enabled', '', lambda top: changelog.need_enabled(str(top)), 'add the line `changelog: fragments` to {}'),
            ('changelog.check', '', lambda top: changelog.check(str(top)), 'line in {})'),
            ('solo_run.inner_loop_brief', 'profile: inner-loop\nfull_gate: make all', lambda top: solo_run.inner_loop_brief(top / 'docs/tickets/t', 'x'), 'no local_gate: line in {})'),
            ('steps.lint_steps', 'profile: inner-loop\nfull_gate: make all',
             lambda top: steps.lint_steps(top / 'docs/tickets/t/plan.md', {1: '## Step 1: x\nlevel: L1\n### Acceptance criteria\n- (guard) `make all`\n'}), 'inner-loop profile, {})'),
            ('steps.pre_verify_action', 'pre_verify_role: ui-designer L1\npre_verify_paths: ui/*',
             lambda top: steps.pre_verify_action(str(top / 'docs/tickets/t'), top / 'docs/tickets/t', str(top / 'docs/tickets/t/builder-L1.md'), []), '(pre_verify_role in {})'),
            ('dispatch.pre_verify_review', '', lambda top: review(top), 'lines of {} (T-0732)'),
            ('lane_shared.config', 'write_areas: on\narea: a x/**\narea: a y/**', lambda top: lane_shared.config(top), 'bad line in {}: `area: a y/**`: the name a is used twice'),
            ('tickets.problems', '', lambda top: tickets.problems([('t', {'id': 'T-0001', 'area': 'x'})], areas=tickets.config_areas(top / '.sdlc')), 'add `areas: <name>, ...` to {file}')):
        for place, path in ((IN_BLOCK, BLOCK), (PLACE, PLACE)):
            top = td / f'say-{re.sub(chr(92) + "W+", "-", what)}-{path == BLOCK}'
            body = f'claim_days: 3\nwork_root: docs/tickets\n{settings}\n'
            for rel, x in ((path, f'{START}\n{body}{END}\n' if path == BLOCK else body), ('.sdlc/keep', ''), ('ui/a', ''),
                           ('docs/tickets/t/handoff.md', '---\nid: T-0001\n---\n\n## Acceptance criteria\n- `make all`\n'), ('docs/tickets/t/builder-L1.md', '')):
                (top / rel).parent.mkdir(parents=True, exist_ok=True)
                (top / rel).write_text(x)
            git(top, 'init', '-q', '-b', 'main')
            commit(top)
            (top / 'ui/a').write_text('changed\n')

            def review(top):
                was, dispatch.prepare = dispatch.prepare, lambda *a, **k: {}
                try:
                    dispatch.pre_verify_review('ui-designer', 'L1', str(top / 'docs/tickets/t/handoff.md'), ['ui/a'], '')
                finally:
                    dispatch.prepare = was
                return (top / 'docs/tickets/t/pre-verify.md').read_text()
            try:
                said = str(call(top))
            except Exception as e:
                said = f'{type(e).__name__}: {e}'
            need(want.format(place, file=top / path) in said, f'{what} with the settings in {path}: {said[-500:]}')
    return bad


def commit_ids(td):
    """Exercise normalization with fixed ids rather than waiting for a lucky commit."""
    from unittest.mock import patch

    box = Box(td / 'ids', PLUGIN, PLACE, '', 'set')
    box.git('checkout', '-q', '--detach')
    box.commit('detached')
    tip = box.git('rev-parse', 'HEAD')
    box.git('checkout', '-q', 'main')
    if tip in box.git('rev-list', '--all').splitlines() or tip not in box.commit_names():
        return ['a commit reachable only through the reflog must still be recognized']
    with patch.object(box, 'git', return_value='dadeeca' + '0' * 33):
        box.said = ['HEAD is now at dadeeca defaced', 'base: main dadeeca']
        first = box.text()
        box.said = ['HEAD is now at 1adeeca defaced', 'base: main 1adeeca']
        if first != 'HEAD is now at <sha> defaced\nbase: main <sha>' or differs(first, box.text()):
            return ['commit ids must be hidden and words preserved']
        box.said[0] = 'HEAD is now at 1adeeca acceded'
        if not differs(first, box.text()):
            return ['a different word must change the result']
    return []


def selftest():
    with tempfile.TemporaryDirectory(prefix='settings-check-') as td, concurrent.futures.ThreadPoolExecutor(8) as pool:
        td = pathlib.Path(os.path.realpath(td))
        bad = fresh_script(td) + commit_ids(td) + searches(td) + follows(td, pool)
        bad += [x for got in pool.map(lambda fault: refusals(td, fault), FAULTS) for x in got]
        bad += [x for got in pool.map(lambda i: versions(td, i), range(len(VERSIONS))) for x in got]
        bad += unusable(td) + places(td) + folder(td)
        bad += [f'roots.KEYS has no {k}' for k in lacks(roots.KEYS)]
        if lacks(set(roots.KEYS) - {'area', 'gate_receipts', 'report.retries', 'risky_paths'}) != ['area', 'gate_receipts', 'report.retries', 'risky_paths']:
            bad.append('a key that roots.KEYS does not have is not reported')
        with contextlib.redirect_stdout(io.StringIO()) as out:
            if compare(td / 'moved', CASES[:1]) != 1 or compare(PLUGIN, CASES[:1]) != 0:
                bad.append(f'compare: the exit code is wrong: {out.getvalue()}')
    print('\n'.join([f'settings_check selftest: FAIL {x}' for x in bad] + [
        f'settings_check selftest: {f"{len(bad)} failed" if bad else "ok"} ({len(PLACES)} places, {len(CASES)} cases, {len(READERS)} readers, {len(FAULTS)} blocks)']))
    return 1 if bad else 0


def main(argv):
    if argv[:1] == ['paths'] and len(argv) < 3:
        bad = paths(*argv[1:] or [PLUGIN])
        print('\n'.join(bad + [f'settings_check paths: {len(bad)} places outside roots.py']))
        return 1 if bad else 0
    if argv[:1] == ['compare'] and len(argv) == 2:
        return compare(pathlib.Path(argv[1]).resolve())
    if argv == ['selftest']:
        return selftest()
    print(__doc__.split('\n\n')[1], file=sys.stderr)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
