"""Exercise the documented bench lookup with a plugin path containing spaces."""
from pathlib import Path
import re
import subprocess
import tempfile
import unittest


class BenchSetup(unittest.TestCase):
    def test_lookup(self):
        guide = (Path(__file__).resolve().parents[1] / 'SKILL.md').read_text()
        command = 'BENCH=$("${CLAUDE_PLUGIN_ROOT}/scripts/bench-dir.sh")'
        documented, = re.findall(r'`(BENCH=[^`]+)`', guide)
        self.assertIn(documented, (command, command.replace('"', '')))
        with tempfile.TemporaryDirectory() as tmp:
            plugin = Path(tmp) / 'plugin root'
            script = plugin / 'scripts' / 'bench-dir.sh'
            script.parent.mkdir(parents=True)
            script.write_text('#!/bin/sh\npwd\n')
            script.chmod(0o700)
            result = subprocess.run(['bash', '-ec', documented + '\nprintf %s "$BENCH"'],
                                    cwd=tmp, env={'CLAUDE_PLUGIN_ROOT': str(plugin)},
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, str(Path(tmp).resolve()))

    def test_format_guide_excluded(self):
        guide = (Path(__file__).resolve().parents[1] / 'SKILL.md').read_text()
        self.assertIn('Exclude `README.md`', guide)


if __name__ == '__main__':
    unittest.main()
