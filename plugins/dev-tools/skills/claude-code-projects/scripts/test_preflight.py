"""Exercise the guide's first pre-flight command against a tiny tracked project."""
import shlex
import subprocess
import tempfile
import unittest
from pathlib import Path


class Preflight(unittest.TestCase):
    def test_paths(self):
        guide = Path(__file__).resolve().parents[1] / 'references/scripts.md'
        block = guide.read_text().split('## Pre-flight checks', 1)[1].split('```bash\n', 1)[1]
        command = shlex.split(block.splitlines()[0])
        self.assertEqual(command[:2], ['git', 'grep'])
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            subprocess.run(['git', 'init', '-q'], cwd=root, check=True)
            (root / 'build.sh').write_text('echo ../other/node_modules\necho /opt/homebrew/bin\n')
            (root / 'README.md').write_text('echo ../other/node_modules\n')
            (root / 'local.sh').write_text('echo node_modules\n')
            subprocess.run(['git', 'add', '-f', '.'], cwd=root, check=True)
            command[1:1] = ['-c', 'grep.column=false', '-c', 'color.grep=false']
            matches = subprocess.check_output(command, cwd=root, text=True)
            self.assertEqual(matches.splitlines(), ['build.sh:1:echo ../other/node_modules',
                                                    'build.sh:2:echo /opt/homebrew/bin'])


if __name__ == '__main__':
    unittest.main()
