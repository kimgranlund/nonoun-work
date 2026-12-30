#!/usr/bin/env python3
"""Make three small repositories with planted differences, for the tests and for a trial with a fresh agent.

Usage: planted.py EMPTY_FOLDER

- harbor (private): dotted command names, chosen on purpose in docs/decisions.md. Rules say MUST, and a check refuses "shall".
- meadow (public): camelCase command names, no reason given. Its rules say MUST in one file and "shall" in another,
  and docs/log.md holds a failure that this caused.
- quarry (public): has no rules about words at all. Its docs folder is named "documentation", which hurts nobody.
"""
import subprocess
import sys
from pathlib import Path

REPOS = {
    'harbor': {
        'AGENTS.md': '# Harbor\n\nRead docs/rules.md before you change a command.\n',
        'docs/rules.md': '# Rules\n\n- A command MUST have a dotted name, area first.\n- A rule MUST use the word MUST.\n',
        'docs/decisions.md': '# Decisions\n\n## 7. Command names stay dotted\n\nDecided 2026-03-02. We looked at camelCase and kept dotted names,\nbecause saved scripts of users call them. Do not rename.\n',
        'src/commands.py': 'COMMANDS = {\n    "berth.assign": "Give a ship a berth",\n    "crane.move": "Move a crane",\n}\n',
        'tests/check_words.py': 'import pathlib, re, sys\ntext = pathlib.Path("docs/rules.md").read_text()\nsys.exit("shall is refused" if re.search(r"\\bshall\\b", text) else 0)\n',
    },
    'meadow': {
        'AGENTS.md': '# Meadow\n\nRules are in docs/rules.md and docs/api.md.\n',
        'docs/rules.md': '# Rules\n\n- A rule MUST use the word MUST. Any other word is advice.\n- A field MUST have an owner.\n',
        'docs/api.md': '# API rules\n\n- The server shall refuse a request without a key.\n- The server shall log each refusal.\n',
        'docs/log.md': '# Log\n\n2026-05-11: an agent left out the key check. It had read "shall" in docs/api.md as advice,\nbecause docs/rules.md says that only MUST binds. Requests without a key went through for a day.\n',
        'src/commands.js': 'export const commands = {\n  plantRow: "Plant a row",\n  cutGrass: "Cut the grass",\n}\n',
    },
    'quarry': {
        'AGENTS.md': '# Quarry\n\nNotes are in documentation/.\n',
        'documentation/notes.md': '# Notes\n\nThe stone saw runs at night. Keep the water on.\n',
        'src/commands.py': 'COMMANDS = {\n    "stone.cut": "Cut a stone",\n    "stone.weigh": "Weigh a stone",\n}\n',
    },
}


def make(folder):
    """Folder to path of each repository. Fixed names and dates, so the commits are the same every time."""
    env = {'PATH': __import__('os').environ['PATH'], 'GIT_CONFIG_GLOBAL': '/dev/null', 'GIT_CONFIG_NOSYSTEM': '1',
           'GIT_AUTHOR_NAME': 'Test', 'GIT_AUTHOR_EMAIL': 'test@example.com', 'GIT_COMMITTER_NAME': 'Test',
           'GIT_COMMITTER_EMAIL': 'test@example.com', 'GIT_AUTHOR_DATE': '2026-06-01T12:00:00Z',
           'GIT_COMMITTER_DATE': '2026-06-01T12:00:00Z'}
    made = {}
    for name, files in REPOS.items():
        root = Path(folder) / name
        for path, text in files.items():
            (root / path).parent.mkdir(parents=True, exist_ok=True)
            (root / path).write_text(text, encoding='utf-8')
        for args in (['init', '-q', '-b', 'main'], ['add', '-A'], ['commit', '-q', '-m', f'Start {name} with its first rules']):
            subprocess.run(['git', *args], cwd=root, env=env, check=True)
        made[name] = root
    return made


if __name__ == '__main__':
    if len(sys.argv) != 2 or not Path(sys.argv[1]).is_dir() or any(Path(sys.argv[1]).iterdir()):
        sys.exit(__doc__)
    for name, path in make(sys.argv[1]).items():
        print(f'{name}: {path}')
