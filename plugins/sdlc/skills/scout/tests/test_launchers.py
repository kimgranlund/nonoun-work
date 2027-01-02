"""Check the commands a reader copies, without executing Markdown or calling a model."""

import re
import shlex
import unittest
from pathlib import Path


class Launchers(unittest.TestCase):
    def test_commands(self):
        skills = Path(__file__).resolve().parents[2]
        for skill, role in (('scout', 'scout'), ('dig', 'archaeologist'),
                            ('research', 'researcher'), ('architect', 'architect')):
            with self.subTest(skill=skill):
                guide = (skills / skill / 'SKILL.md').read_text(encoding='utf-8')
                if skill == 'dig':
                    # Double quotes let the shell expand $7 in a price question.
                    self.assertIn("dig ['<path>'] [--question '<question>']", guide)
                self.assertIn("--routing-reason '<why>'", guide)
                commands = re.findall(r'`([^`\n]*/scripts/(?:dispatch\.py|run\.sh)[^`\n]*)`', guide)
                level = 'L2' if skill == 'research' else 'L1'
                values = {'<level>': level, '<why>': 'one question',
                          '<handoff.md>': 'work queue/cart/handoff.md',
                          '<dispatch_file>': 'work queue/cart/run.json',
                          '${CLAUDE_PLUGIN_ROOT}': 'installed plugins/sdlc'}
                for key, value in values.items():
                    commands = [cmd.replace(key, value) for cmd in commands]
                args = [role, level, values['<handoff.md>']]
                scripts = values['${CLAUDE_PLUGIN_ROOT}'] + '/scripts/'
                dispatch = ['python3', scripts + 'dispatch.py']
                self.assertCountEqual([shlex.split(cmd) for cmd in commands], [
                    ['SDLC_BACKEND=codex', 'SDLC_CODEX_TRANSPORT=subagent',
                     'SDLC_ROUTING_REASON=one question', scripts + 'run.sh', *args],
                    [*dispatch, 'prepare', *args, '--routing-reason', 'one question'],
                    [*dispatch, 'record', values['<dispatch_file>'], '--agent-id', '<id>',
                     '--tokens', '<n>', '--tool-uses', '<n>', '--duration-ms', '<ms>'],
                    [*dispatch, 'prune'], [*dispatch, 'prune', '--done', '<name>'],
                ])


if __name__ == '__main__':
    unittest.main()
