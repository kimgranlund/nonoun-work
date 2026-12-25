#!/usr/bin/env python3
"""settings_check.py: every script and hook reads the project settings through roots.py (T-1336).

  settings_check.py paths [<plugin dir>]     one line per place outside roots.py that builds the path of the settings file; exit 1 when there is one
  settings_check.py compare <plugin dir>     run every case below with this plugin and with another version of it, once per state of
                                             the settings file, and print what differs; exit 1 when something does
  settings_check.py selftest

roots.settings_path(state) is the one place that knows the file, and roots.read_config(state) reads it. A Python script calls them, a shell
script asks `roots.py settings-path <state dir>...`, and the Python inside a hook imports roots.

paths looks at each .py and .sh file of a plugin. In Python: a string that is `config` or a path ending in `/config`, or in `:config` as in a
commit, also as a part of an f-string. In shell, and in the Python inside it: a quoted `config`, or `/config` at the end of a word, outside comments.
Not reported: the arguments of `git config`, the code of a selftest (TESTS, TEST_FILES, and what only such code uses), which writes such files for
its fixtures, and the lines of NOT_A_READ, each with its reason.
It cannot see a name put together from pieces ('con' + 'fig') or a path inside a longer text (a command line in one string).

The cases (CASES) run the commands that depend on a setting in a throwaway repository and keep what they print and leave behind. selftest runs each one
as it is, with no settings, and with a copy of the plugin whose roots.settings_path names another file, where the settings then are: the third
must give what the first gave, and the second must not. Then it puts one reader at a time back to its own path (READERS), which must make its case red.
"""
import ast, concurrent.futures, contextlib, io, os, pathlib, re, shutil, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
PLUGIN = HERE.parent
PLACE, MOVED = '.sdlc/config', 'moved.settings'  # where the settings are, and where the copy of the plugin looks for them
TEST_FILES = re.compile(r'(?:^|/)(?:_vendor|fixtures|lanes_tests|bench/results)/|(?:^|/)(?:settings_check\.py|[\w-]+-selftest\.(?:py|sh)|test_\w+\.py|selftest\.py)$')
TESTS = re.compile(r'self[-_]?test|^case_')  # in the name of a function
# (file, a text on the line, why that `config` is no settings file)
NOT_A_READ = (
    ('hooks/block-repo-format.sh', "'version', 'server'", 'a subcommand of ruff'),
    ('hooks/warn-risky-change.sh', 'touches paths .sdlc/config lists', 'the text of the reminder'),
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
        (self.top / '.git' / 'info' / 'exclude').write_text(f'{PLACE}\n{MOVED}\n')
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
            self.place.write_bytes({'empty': b'', 'garbled': self.settings.encode() + b'\xff\xfe\n'}.get(self.state, self.settings.encode()))
            if self.state == 'locked':
                self.place.chmod(0)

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
            self.note('settings', repr((top / place).read_bytes()))

    def again(self, text, top=None):
        """Other settings for the rest of a case that runs with settings, also in a folder below."""
        if self.state == 'set':
            p = (top or self.top) / self.place.relative_to(self.top)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text)

    def text(self):
        s = '\n'.join(self.said)
        for path in (self.plugin, HERE.parent):
            s = s.replace(os.path.realpath(path), '<plugin>')
        s = s.replace(os.path.realpath(self.base), '<base>').replace(str(self.base), '<base>')
        # the real place by its name; a full path to the old one stays, since no text is written that way
        s = re.sub(re.escape(self.place.relative_to(self.top).as_posix()) + r'|(?<![/\w])' + re.escape(PLACE), '<settings>', s)
        s = re.sub(r'Traceback \(most recent call last\):\n(?:[ \t].*\n)+', 'Traceback\n', s)
        s = re.sub(r'\b\d{4}-\d\d-\d\d(?:[T ][\d:.]+(?:Z|[+-][\d:]+)?)?', '<date>', s)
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
    ('fleet_collect.py', 'nested_tickets', case_readers),
    ('fleet_collect.py', 'work_root', case_work_root_readers),
    ('gate_receipt.py', 'reuse_off', case_readers),
    ('lane_opening.py', 'probe', case_probe),
    ('lane_shared.py', 'config', case_write_areas),
    ('lane_shared.py', 'config', case_writer_limit),
    ('lane_shared.py', 'config', case_land_gate),
    ('lane_shared.py', 'config', case_gate_files),
    ('loosened.py', 'CONFIG', case_commit),
    ('onboard.py', 'SDLC_CONFIG_PATH', case_onboard),
    ('plugin_min.py', 'config_path', case_plugin_min),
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
    ('records.sh', ('python3 "$_records_home/roots.py" settings-path "$@"', "printf '%s/config\\n' \"$@\""), case_records_sh),
    ('../hooks/warn-risky-change.sh', ("roots.read_config(os.path.join(top, '.sdlc'))", "open(os.path.join(top, '.sdlc', 'config')).read()"), case_risky_paths),
)
CALL = re.compile(r'\b(?:sdlc_)?roots\.(settings_path|read_config)\(')
OWN = """

def _own_settings_path(state):
    import pathlib
    return pathlib.Path(state) / 'config'


def _own_read_config(state):
    path = _own_settings_path(state)
    return path.read_text(encoding='utf-8') if path.is_file() else None

"""


def said(base, plugin, place, case, settings, state='set'):
    """What a case prints and leaves with a plugin, the settings file at place in the state given."""
    with tempfile.TemporaryDirectory(dir=base) as td:
        b = Box(pathlib.Path(os.path.realpath(td)) / 'b', plugin, place, settings, state)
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
    path.unlink()  # a hard link would change the other copies too
    path.write_text(text, encoding='utf-8')


def moved(dest):
    """A copy of this plugin that has its settings at MOVED."""
    scripts = copy(PLUGIN, dest, shutil.copy2)
    text = (scripts / 'roots.py').read_text(encoding='utf-8')
    rewrite(scripts / 'roots.py', text.replace("    return pathlib.Path(state) / 'config'\n", f"    return pathlib.Path(state).parent / '{MOVED}'\n"))
    subprocess.run([sys.executable, '-m', 'compileall', '-q', str(scripts)], check=True, capture_output=True)  # so a copy compiles only what it changed
    return dest


def turned_back(src, dest, name, reader):
    """A copy of plugin src in which one reader (a row of READERS) names the settings file itself. One that does not use roots stays as it is."""
    path = copy(src, dest) / name
    text = path.read_text(encoding='utf-8')
    if isinstance(reader, tuple):
        rewrite(path, text.replace(*reader))
        return dest
    lines = text.splitlines(keepends=True)
    node = next(n for n in ast.parse(text).body if getattr(n, 'name', None) == reader or reader in [getattr(t, 'id', '') for t in getattr(n, 'targets', ())])
    part = CALL.sub(r'_own_\1(', ''.join(lines[node.lineno - 1:node.end_lineno]))
    at = next(i for i, x in enumerate(lines) if re.match(r'import roots\b', x)) + 1
    rewrite(path, ''.join(lines[:at]) + OWN + ''.join(lines[at:node.lineno - 1]) + part + ''.join(lines[node.end_lineno:]))
    return dest


def follows(td, pool):
    """What is wrong with the readers: a case that does not depend on the settings, one that does not follow them to another file, and a reader
    whose own path no case sees."""
    away, bad = moved(td / 'moved'), []
    runs = {case: [pool.submit(said, td, plugin, place, case, settings, state) for plugin, place, state in (
        (PLUGIN, PLACE, 'set'), (PLUGIN, PLACE, 'missing'), (away, MOVED, 'set'))] for case, settings in CASES}
    for case, got in runs.items():
        here, none, there = (x.result() for x in got)
        bad += [f'{case.__name__}: {why}: {d}' for why, d in (
            ('it says the same with no settings', '' if differs(here, none) else 'nothing differs'), ('with the settings in another file', differs(here, there))) if d]

    def back(i):
        name, reader, case = READERS[i]
        label = f'{name} {reader if isinstance(reader, str) else "with its own path"}, {case.__name__}'
        d = differs(runs[case][0].result(), said(td, turned_back(away, td / f'back{i}', name, reader), MOVED, case, dict(CASES)[case]))
        return label, d
    for label, d in pool.map(back, range(len(READERS))):
        if d:
            print(f'settings_check selftest: red with its own path ({label}): {d[:160]}')
        else:
            bad.append(f'{label}: nothing is red when it names the file itself')
    return bad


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
    skip |= {id(x) for n in tree.body if rel == 'scripts/roots.py' and getattr(n, 'name', '') == 'settings_path' for x in ast.walk(n)}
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


def paths(plugin):
    """The places outside roots.settings_path that build the path of the settings file, and the rows of NOT_A_READ that no line needs."""
    plugin, files = pathlib.Path(plugin), {}
    for p in sorted([*plugin.rglob('*.py'), *plugin.rglob('*.sh')]):
        if not TEST_FILES.search(p.relative_to(plugin).as_posix()):
            files[p.relative_to(plugin).as_posix()] = p.read_text(encoding='utf-8')
    bad, used = [], set()
    for rel, text in files.items():
        lines = text.splitlines()
        found = python_places(rel, files) if rel.endswith('.py') else shell_places(text)
        for n in sorted(set(found)):
            row = next((r for r in NOT_A_READ if r[0] == rel and r[1] in lines[n - 1]), None)
            used.add(row)
            if not row:
                bad.append(f'{rel}:{n}: it builds the path of the settings file; use roots.read_config(state) or roots.settings_path(state), '
                           f'in shell `roots.py settings-path <state dir>`: {lines[n - 1].strip()[:120]}')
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
    ('the function in roots.py', 'scripts/roots.py', "def settings_path(state):\n    return state / 'config'\n", []),
    ('another function in roots.py', 'scripts/roots.py', IN + "top / 'config'\n", [2]),
    ('settings_path in another script', 'scripts/a.py', "def settings_path(state):\n    return state / 'config'\n", [2]),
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


def selftest():
    with tempfile.TemporaryDirectory(prefix='settings-check-') as td, concurrent.futures.ThreadPoolExecutor(8) as pool:
        td = pathlib.Path(os.path.realpath(td))
        bad = searches(td) + follows(td, pool)
        with contextlib.redirect_stdout(io.StringIO()) as out:
            if compare(td / 'moved', CASES[:1]) != 1 or compare(PLUGIN, CASES[:1]) != 0:
                bad.append(f'compare: the exit code is wrong: {out.getvalue()}')
    print('\n'.join([f'settings_check selftest: FAIL {x}' for x in bad] + [
        f'settings_check selftest: {f"{len(bad)} failed" if bad else "ok"} ({len(PLACES)} places, {len(CASES)} cases, {len(READERS)} readers)']))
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
