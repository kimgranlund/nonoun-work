"""Run the bakery example from the guide in an empty folder."""
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
GUIDE = (SKILL / 'SKILL.md').read_text(encoding='utf-8')


class Offline(unittest.TestCase):
    def test_bakery(self):
        before_setup = GUIDE.partition('## Try it offline')[2].partition('## Build it')[0]
        blocks = re.findall(r'```js\n(.*?)\n```', before_setup, re.S)
        self.assertEqual(len(blocks), 2)
        self.assertIn('`node check.mjs`', before_setup)
        with tempfile.TemporaryDirectory() as folder:
            for name, code in zip(('worker.mjs', 'check.mjs'), blocks):
                (Path(folder) / name).write_text(code, encoding='utf-8')
            result = subprocess.run(['node', 'check.mjs'], cwd=folder, check=True,
                                    capture_output=True, text=True, timeout=10)
            self.assertEqual(result.stdout.splitlines(), ['1', '2'])

    def test_deploy_filename(self):
        self.assertTrue((SKILL / 'templates/deploy.yml').is_file())
        self.assertIn('templates/deploy.yml` to `.github/workflows/deploy.yml', GUIDE)
        self.assertIn('gh workflow run deploy.yml ', GUIDE)
        self.assertIn('gh run list --workflow deploy.yml', GUIDE)


if __name__ == '__main__':
    unittest.main()
